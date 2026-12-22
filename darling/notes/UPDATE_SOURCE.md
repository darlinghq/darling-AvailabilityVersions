# Notes

* The generated files in `gen/` come from the tools in this repository
  (`availability`, `availability.dsl`, `templates/`). Since AvailabilityVersions-157.2
  Apple builds them with CMake instead of `make`; the equivalent steps are:

  ```
  python3 availability --av_version <version> --preprocess availability <obj>/availability
  chmod +x <obj>/availability
  for t in AvailabilityVersions.h VersionMap.h for_dyld_priv.inc; do
      python3 <obj>/availability --preprocess templates/$t <obj>/$t
  done
  ```

  and the results are installed as
  `gen/usr/include/AvailabilityVersions.h`,
  `gen/usr/local/include/dyld/VersionMap.h`,
  `gen/usr/local/include/dyld/for_dyld_priv.inc` and
  `gen/usr/local/libexec/availability.pl`
  (`gen/System/Library/Frameworks/Kernel.framework/.../AvailabilityVersions.h` is a
  symlink to the first one, as in Apple's `install_symlink`).
* `availability` differs from Apple's in one line: `VERSION_MAP()` keeps the platforms in
  declaration order instead of sorting them, because clang warns about designated
  initializers that are out of order. Keep that change when updating.
