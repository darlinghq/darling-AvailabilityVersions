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
* The sets from 2023.15.1 to 2025.6.0 in `availability.dsl` are ours (measured, with our own names), not
  Apple's. Compare them with Apple's when Apple publishes a newer AvailabilityVersions.
  Only macOS and iOS were added. tvOS and watchOS were measured too (simulators, up to 26.5 only) and are left out on
  purpose, as no Darling program runs as them: their columns repeat the last published version, too old for the new
  sets. bridgeOS, DriverKit and visionOS weren't measured.
