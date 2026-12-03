import os
import textwrap

from conan import ConanFile
from conan.tools.cmake import CMake, CMakeToolchain, cmake_layout
from conan.tools.files import collect_libs, copy
from conan.tools.files import get, rmdir, save, patch
from conan.tools.scm import Version

required_conan_version = ">=2.2.2"


class ConanRecipe(ConanFile):
    name = "zlib"
    version = "1.4"
    homepage = "https://zlib.net"
    license = "Zlib"
    description = "A Massively Spiffy Yet Delicately Unobtrusive Compression Library"
    settings = "os", "arch", "compiler", "build_type"
    package_type = "static-library"
    exports_sources = "patches/*.patch"

    def configure(self):
        self.settings.rm_safe("compiler.libcxx")
        self.settings.rm_safe("compiler.cppstd")

    def layout(self):
        cmake_layout(self, src_folder="src")

    def source(self):
        v = Version(self.version)
        vstr = f"{v.major}.{v.minor}" + ("" if v.patch is None or v.patch == 0 else f".{v.patch}")
        get(
            self,
            sha256="02dd159783677a749c04adbdd02b55b8a2bcc7e054f51b76b549199a916ad584",
            url=f"https://github.com/madler/zlib/releases/download/v{vstr}/zlib-{vstr}.tar.gz",
            strip_root=True,
        )
        patch(self, patch_file="patches/001-debug_postfix.patch")
        patch(self, patch_file="patches/002-win32_static_postfix.patch")

    def generate(self):
        tc = CMakeToolchain(self)
        tc.variables["CMAKE_DEBUG_POSTFIX"] = "_d"
        tc.variables["BUILD_SHARED_LIBS"] = False
        tc.variables["ZLIB_BUILD_TESTING"] = False
        tc.variables["ZLIB_BUILD_SHARED"] = False
        tc.variables["ZLIB_BUILD_STATIC"] = True
        tc.variables["CMAKE_POSITION_INDEPENDENT_CODE"] = True
        tc.variables["CMAKE_WINDOWS_EXPORT_ALL_SYMBOLS"] = True
        tc.variables["CMAKE_C_VISIBILITY_PRESET"] = "default"
        tc.variables["CMAKE_CXX_VISIBILITY_PRESET"] = "default"
        tc.variables["CMAKE_VISIBILITY_INLINES_HIDDEN"] = False

        tc.variables["SKIP_INSTALL_ALL"] = False
        tc.variables["SKIP_INSTALL_LIBRARIES"] = False
        tc.variables["SKIP_INSTALL_HEADERS"] = False
        tc.variables["SKIP_INSTALL_FILES"] = True

        tc.variables["INSTALL_LIB_DIR"] = "lib"
        tc.variables["INSTALL_INC_DIR"] = "include"

        tc.cache_variables["CMAKE_INSTALL_PREFIX"] = ""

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
        rmdir(self, os.path.join(self.package_folder, "share"))
        self._cmake_module_file_write()

    def package_info(self):
        self.cpp_info.set_property("cpe", f"cpe:2.3:a:zlib:zlib:{self.version}:*:*:*:*:*:*:*")
        self.cpp_info.set_property("purl", f"pkg:github/madler/zlib@v{self.version}")
        self.cpp_info.set_property("cmake_find_mode", "both")
        self.cpp_info.set_property("cmake_file_name", "ZLIB")
        self.cpp_info.set_property("cmake_target_name", "ZLIB::ZLIB")
        self.cpp_info.set_property("pkg_config_name", "zlib")
        self.cpp_info.set_property("cmake_build_modules", [self._cmake_module_file])
        self.cpp_info.set_property("cmake_find_package", [self._cmake_module_file])
        self.cpp_info.libs = collect_libs(self)

    @property
    def _cmake_module_file(self):
        return os.path.join("lib", "cmake", f"{self.name}-variables.cmake")

    def _cmake_module_file_write(self):
        v = Version(self.version)
        file = os.path.join(self.package_folder, self._cmake_module_file)
        content = textwrap.dedent(
            f"""\
            if(NOT TARGET ZLIB::ZLIBSTATIC)
                add_library(ZLIB::ZLIBSTATIC ALIAS ZLIB::ZLIB)
            endif()

            set(ZLIB_FOUND TRUE)
            set(ZLIB_LIBRARY ZLIB::ZLIB)
            set(ZLIB_VERSION "{self.version}")
            set(ZLIB_VERSION_STRING "{self.version}")
            set(ZLIB_VERSION_MAJOR {v.major})
            set(ZLIB_VERSION_MINOR {v.minor})
            set(ZLIB_VERSION_PATCH {v.patch or 0})
            set(ZLIB_VERSION_TWEAK 0)
            set(ZLIB_MAJOR_VERSION {v.major})
            set(ZLIB_MINOR_VERSION {v.minor})
            set(ZLIB_PATCH_VERSION {v.patch or 0})
            """
        )
        save(self, file, content)
