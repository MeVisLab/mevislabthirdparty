from conan import ConanFile
from conan.tools.cmake import CMake, CMakeDeps, CMakeToolchain, cmake_layout
from conan.tools.files import patch, collect_libs, copy, get, rmdir
from conan.tools.microsoft import is_msvc
import os

required_conan_version = ">=2.32.0"


class ConanRecipe(ConanFile):
    name = "assimp"
    version = "6.0.6"
    homepage = "https://www.assimp.org"
    description = "library to import and export various 3d-model-formats including scene-post-processing to generate missing render data"
    license = "BSD-3-Clause"
    package_type = "shared-library"
    settings = "os", "arch", "compiler", "build_type"
    exports_sources = "patches/*.patch"

    def layout(self):
        cmake_layout(self, src_folder="src")

    def requirements(self):
        self.requires("zlib/[>=1.2.13]")
        self.requires("minizip/[>=1.3]")
        self.requires("pugixml/[>=1.15]", transitive_headers=True)

    def source(self):
        get(
            self,
            sha256="951667a2d0f2068456a34ef017645d82e0f3d0eabc36440384fbe3054f665407",
            url=f"https://github.com/assimp/assimp/archive/v{self.version}.zip",
            strip_root=True,
        )
        patch(self, patch_file="patches/001-no_pkgconfig_minizip.patch")
        patch(self, patch_file="patches/002-zlib_names.patch")
        patch(
            self,
            patch_file="patches/003-minizip.patch",
            patch_description="Use the minizip package instead of the bundled copy",
        )
        rmdir(self, os.path.join(self.source_folder, "contrib", "unzip"))
        patch(
            self,
            patch_file="patches/004-pugixml.patch",
            patch_description="Use the pugixml package instead of the bundled copy",
        )
        rmdir(self, os.path.join(self.source_folder, "contrib", "pugixml"))

    def generate(self):
        tc = CMakeToolchain(self)
        tc.variables["CMAKE_DEBUG_POSTFIX"] = "_d"
        tc.variables["BUILD_SHARED_LIBS"] = True
        tc.variables["ASSIMP_WARNINGS_AS_ERRORS"] = False
        tc.variables["ASSIMP_DOUBLE_PRECISION"] = False
        tc.variables["ASSIMP_BUILD_ASSIMP_TOOLS"] = False
        tc.variables["ASSIMP_BUILD_TESTS"] = False
        tc.variables["ASSIMP_BUILD_SAMPLES"] = False
        tc.variables["ASSIMP_BUILD_MINIZIP"] = False
        tc.variables["ASSIMP_INSTALL_PDB"] = False
        tc.variables["ASSIMP_IGNORE_GIT_HASH"] = True
        tc.variables["ASSIMP_BUILD_ZLIB"] = False

        if self.settings.os == "Windows":
            tc.preprocessor_definitions["NOMINMAX"] = 1
        tc.cache_variables["CMAKE_POLICY_DEFAULT_CMP0077"] = "NEW"  # to avoid warnings

        if self.settings.os == "Linux":
            tc.extra_sharedlinkflags.append("-Wl,--exclude-libs,ALL")
            tc.variables["CMAKE_C_VISIBILITY_PRESET"] = "hidden"
        tc.generate()

        cd = CMakeDeps(self)
        cd.generate()

    def build(self):
        cmake = CMake(self)
        cmake.configure()
        cmake.build()

    def package(self):
        copy(self, "LICENSE", src=self.source_folder, dst=os.path.join(self.package_folder, "licenses"))
        copy(
            self,
            "*.pdb",
            src=os.path.join(self.build_folder, "bin"),
            dst=os.path.join(self.package_folder, "bin"),
            keep_path=False,
        )
        cmake = CMake(self)
        cmake.install()
        rmdir(self, os.path.join(self.package_folder, "lib", "cmake"))
        rmdir(self, os.path.join(self.package_folder, "lib", "pkgconfig"))

    def package_info(self):
        self.cpp_info.set_property("cpe", f"cpe:2.3:a:assimp:assimp:{self.version}:*:*:*:*:*:*:*")
        self.cpp_info.set_property("purl", f"pkg:github/assimp/assimp@v{self.version}")
        self.cpp_info.set_property("cmake_file_name", "assimp")
        self.cpp_info.set_property("cmake_target_name", "assimp::assimp")
        self.cpp_info.set_property("pkg_config_name", "assimp")
        self.cpp_info.libs = collect_libs(self)
        if is_msvc(self):
            self.cpp_info.defines.append("ASSIMP_DLL")
        if self.settings.os == "Linux":
            self.cpp_info.system_libs = ["rt", "m", "pthread"]
