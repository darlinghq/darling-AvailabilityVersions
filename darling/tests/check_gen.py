#!/usr/bin/env python3
# Checks the committed gen/ files: they are what the sources generate (darling/notes/UPDATE_SOURCE.md), and the version
# set table that dyld searches rises. Mutants of gen/ must each be reported.
# usage: python3 darling/tests/check_gen.py [checkout]
import os
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile

ROOT = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else pathlib.Path(__file__).parents[2]).resolve()
TOOL = 'usr/local/libexec/availability.pl'
# gen/ path of each generated file, and the template it comes from (none for the tool itself)
FILES = {
    'usr/include/AvailabilityVersions.h': 'AvailabilityVersions.h',
    'usr/local/include/dyld/VersionMap.h': 'VersionMap.h',
    'usr/local/include/dyld/for_dyld_priv.inc': 'for_dyld_priv.inc',
    TOOL: None,
}
VERSION_MAP = 'usr/local/include/dyld/VersionMap.h'
KERNEL_LINK = 'System/Library/Frameworks/Kernel.framework/Versions/A/Headers/AvailabilityVersions.h'
failures = 0


def check(desc, ok, detail=''):
    global failures
    failures += not ok
    print(f"{'PASS' if ok else 'FAIL'} {desc}" + ('' if ok or not detail else f': {detail}'))


def generate(out):
    out.mkdir()
    # it would cut the sets off after the one of that kernel
    env = {key: value for key, value in os.environ.items() if key != 'RC_DARWIN_KERNEL_VERSION'}
    tool = out / 'availability'
    subprocess.run([sys.executable, ROOT / 'availability', '--av_version', 'Local',
                    '--preprocess', ROOT / 'availability', tool], check=True, env=env)
    for name, template in FILES.items():
        target = out / name
        target.parent.mkdir(parents=True, exist_ok=True)
        if template:
            subprocess.run([sys.executable, tool, '--preprocess', ROOT / 'templates' / template, target], check=True, env=env)
        else:
            shutil.copyfile(tool, target)


def differences(made, gen):
    wrong = [name for name in FILES
             if not (gen / name).is_file() or (made / name).read_bytes() != (gen / name).read_bytes()]
    if (gen / TOOL).is_file() and not (gen / TOOL).stat().st_mode & 0o100:
        wrong.append(f'{TOOL} (not executable)')
    link = gen / KERNEL_LINK
    if not link.is_symlink() or link.resolve() != (gen / 'usr/include/AvailabilityVersions.h').resolve():
        wrong.append(KERNEL_LINK)
    present = {str(p.relative_to(gen)) for p in gen.rglob('*') if not p.is_dir()}
    return wrong + sorted(present - set(FILES) - {KERNEL_LINK})


def table_problems(text):
    rows = [{key: int(value, 16) for key, value in re.findall(r'\.(\w+) = (0x[0-9a-f]+)', row)}
            for row in re.findall(r'\{ (\.set = [^}]*)\}', text)]
    size = re.search(r'std::array<VersionSetEntry, (\d+)>', text)
    if not size or int(size[1]) != len(rows) or not rows:
        return [f'read {len(rows)} rows of the table']
    problems = []
    for before, after in zip(rows, rows[1:]):
        if after['set'] <= before['set']:
            problems.append(f"set {after['set']:#x} does not rise above {before['set']:#x}")
        # a platform the row does not name is 0 in C
        problems += [f"set {after['set']:#x}: {platform} goes down" for platform in before
                     if platform != 'set' and after.get(platform, 0) < before[platform]]
    return problems


with tempfile.TemporaryDirectory() as tmp:
    tmp = pathlib.Path(tmp)
    made, gen = tmp / 'made', ROOT / 'gen'
    generate(made)
    wrong = differences(made, gen)
    check('gen/ is what the sources generate', not wrong, ', '.join(wrong))
    table = (gen / VERSION_MAP).read_text() if (gen / VERSION_MAP).is_file() else ''
    problems = table_problems(table)
    check('the sets rise and no platform goes down', not problems, '; '.join(problems))

    def writable_copy(name):
        copy = tmp / name
        shutil.copytree(gen, copy, symlinks=True)
        for path in [copy, *copy.rglob('*')]:
            if not path.is_symlink():
                path.chmod(path.stat().st_mode | 0o200)
        return copy

    # a mutant of a file that is already wrong proves nothing
    if not wrong:
        for number, name in enumerate(FILES):
            copy = writable_copy(f'gen{number}')
            data = bytearray((copy / name).read_bytes())
            data[len(data) // 2] ^= 1
            (copy / name).write_bytes(data)
            check(f'mutant fails: a changed byte in {name}', differences(made, copy) == [name])

        copy = writable_copy('unexecutable')
        (copy / TOOL).chmod(0o644)
        check('mutant fails: the tool is not executable', differences(made, copy) == [f'{TOOL} (not executable)'])

    if not problems:
        lines = table.splitlines(keepends=True)
        rows = [i for i, line in enumerate(lines) if '.set = ' in line]

        def mutant(desc, expected, changes):
            changed = list(lines)
            for index, line in changes.items():
                assert line != lines[index], f"mutant '{desc}' changes nothing"
                changed[index] = line
            found = table_problems(''.join(changed))
            check(f'mutant fails: {desc}', any(expected in problem for problem in found), '; '.join(found))

        first, last = rows[-2], rows[-1]
        mutant('two sets swapped', 'does not rise', {first: lines[last], last: lines[first]})
        mutant('a set repeated', 'does not rise',
               {last: re.sub(r'\.set = \w+', re.search(r'\.set = \w+', lines[first])[0], lines[last])})
        mutant('a version drops', 'macos goes down',
               {last: re.sub(r'\.macos = \w+', '.macos = 0x000a0700', lines[last])})
        mutant('a platform is left out', 'ios goes down', {last: re.sub(r' \.ios = \w+,', '', lines[last])})

sys.exit(1 if failures else 0)
