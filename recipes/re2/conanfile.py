from conan import ConanFile
from conan.tools.cmake import CMake, CMakeDeps, CMakeToolchain, cmake_layout
from conan.tools.files import copy, get, patch, rmdir, collect_libs
import os

required_conan_version = ">=2.32.0"


class ConanRecipe(ConanFile):
    name = "re2"
    version = "20251105"
    homepage = "https://github.com/google/re2"
    description = "Fast, safe, thread-friendly regular expression library"
    license = "BSD-3-Clause"
    package_type = "shared-library"
    settings = "os", "arch", "compiler", "build_type"
    exports_sources = ["patches/*"]

    def requirements(self):
        self.requires("abseil/[>=20230802.1]", transitive_headers=True)

    def layout(self):
        cmake_layout(self, src_folder="src")

    def source(self):
        year, month, day = self.version[0:4], self.version[4:6], self.version[6:]
        get(
            self,
            sha256="87f6029d2f6de8aa023654240a03ada90e876ce9a4676e258dd01ea4c26ffd67",
            url=f"https://github.com/google/re2/archive/{year}-{month}-{day}.tar.gz",
            strip_root=True,
        )
        patch(
            self,
            patch_file="patches/001-std_call_once.patch",
            patch_description="Use std::call_once in the public header to keep abseil out of the library interface",
        )

    def generate(self):
        deps = CMakeDeps(self)
        deps.generate()
        tc = CMakeToolchain(self)
        tc.variables["CMAKE_DEBUG_POSTFIX"] = "_d"
        tc.variables["BUILD_SHARED_LIBS"] = True
        tc.variables["RE2_BUILD_TESTING"] = False
        tc.variables["CMAKE_INSTALL_RPATH"] = "$ORIGIN;$ORIGIN/../lib"
        if self.settings.os == "Linux":
            tc.extra_sharedlinkflags.append("-Wl,--exclude-libs,ALL")
        tc.generate()

    def build(self):
        cmake = CMake(self)
        cmake.configure()
        cmake.build()

    def package(self):
        copy(self, "LICENSE", src=self.source_folder, dst=os.path.join(self.package_folder, "licenses"))
        copy(self, "*.pdb", src=self.build_folder, dst=os.path.join(self.package_folder, "bin"), keep_path=False)
        cmake = CMake(self)
        cmake.install()
        rmdir(self, os.path.join(self.package_folder, "lib", "cmake"))
        rmdir(self, os.path.join(self.package_folder, "lib", "pkgconfig"))

    def package_info(self):
        # self.cpp_info.set_property("cpe", "")  # No CPE (yet)?
        year, month, day = self.version[0:4], self.version[4:6], self.version[6:]
        self.cpp_info.set_property("purl", f"pkg:github/google/re2@{year}-{month}-{day}")
        self.cpp_info.set_property("cmake_file_name", "re2")
        self.cpp_info.set_property("cmake_target_name", "re2::re2")
        self.cpp_info.set_property("cmake_config_version_compat", "AnyNewerVersion")
        self.cpp_info.set_property("pkg_config_name", "re2")
        self.cpp_info.libs = collect_libs(self)
        self.cpp_info.requires = ["abseil::absl_config"]
        if self.settings.os == "Linux":
            self.cpp_info.system_libs = ["m", "pthread"]
