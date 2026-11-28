# SuperTuxKart for Sailfish OS (aarch64).
# Based on the sailfishos:chum:testing packaging by nephros.

%define _buildhost reproducible-builder
%define orgname net.supertuxkart
%define appname supertuxkart

Name:       supertuxkart
Summary:    3D Kart Racing Game
Version:    1.5
Release:    1
Group:      Games
License:    GPLv3+
URL:        https://github.com/JimKnopfIoT/supertuxkart-sailfishos
Source0:    https://github.com/supertuxkart/stk-code/archive/refs/tags/%{version}.tar.gz
Source1:    https://github.com/supertuxkart/stk-assets-mobile/releases/download/%{version}/stk-assets-lq.zip
Source2:    %{name}.svg
# from the Chum package (nephros)
Patch0:     SailfishOS-Pulseaudio.patch
Patch1:     SailfishOS-SailJail.patch
# Sailfish OS port
Patch2:     0001-Work-around-libhybris-TLS-crash-in-the-Mali-driver.patch
Patch3:     0002-Create-nested-XDG-data-directories-recursively.patch
Patch4:     0003-Sailfish-OS-gyro-steering-and-tilt-speed-control-via.patch
# output orientation; can go once SDL handles it (SDL3/sdl2compat)
Patch5:     0004-Sailfish-OS-landscape-output-on-the-portrait-composi.patch
Patch6:     0005-Sailfish-OS-first-run-defaults.patch
Requires:   %{name}-data = %{version}
Requires:   qt5-qtsensors-plugin-sensorfw
BuildRequires:  pkgconfig(sdl2)
BuildRequires:  pkgconfig(egl)
BuildRequires:  pkgconfig(glesv2)
BuildRequires:  pkgconfig(wayland-client)
BuildRequires:  pkgconfig(wayland-egl)
BuildRequires:  pkgconfig(openal)
BuildRequires:  pkgconfig(openssl)
BuildRequires:  pkgconfig(freetype2)
BuildRequires:  pkgconfig(harfbuzz)
BuildRequires:  pkgconfig(libcurl)
BuildRequires:  pkgconfig(libturbojpeg)
BuildRequires:  pkgconfig(libpng)
BuildRequires:  pkgconfig(ogg)
BuildRequires:  pkgconfig(vorbis)
BuildRequires:  pkgconfig(sqlite3)
BuildRequires:  pkgconfig(zlib)
BuildRequires:  pkgconfig(Qt5Sensors)
BuildRequires:  cmake
BuildRequires:  unzip
BuildRequires:  sailfish-svg2png
BuildRequires:  desktop-file-utils

%description
SuperTuxKart is a 3D open-source arcade racer with a variety of characters,
tracks, and modes to play.

This build fixes the crash right after OpenGL initialisation seen on some
libhybris devices, runs in landscape, supports tilt steering (and tilt
throttle) and starts with touch controls enabled. Low quality assets are
included.

User config: ~/.config/%{orgname}/%{appname}
User data:   ~/.local/share/%{orgname}/%{appname}

%package data
Summary:    Game data and assets for %{name}
License:    GPLv3+ and CC-BY and CC-BY-SA and Public Domain
BuildArch:  noarch
AutoReqProv: 0
Provides:   %{name}-data = %{version}

%description data
%{summary}.

%prep
%setup -q -n stk-code-%{version}
%patch0 -p1
%patch1 -p1
%patch2 -p1
%patch3 -p1
%patch4 -p1
%patch5 -p1
%patch6 -p1
rm -rf ../stk-assets
unzip -qq -d ../stk-assets %{SOURCE1}

%build
# -ffile-prefix-map keeps the build directory out of __FILE__ strings.
TOPDIR="$(cd .. && pwd)"
export CFLAGS="-ffile-prefix-map=${TOPDIR}/= -O2 -pipe -g -fexceptions -fstack-protector-strong -march=armv8-a -DMESA_EGL_NO_X11_HEADERS -DEGL_NO_X11 -DSAILFISHOS"
export CXXFLAGS="$CFLAGS"
mkdir -p build-sfos
cd build-sfos
# Flags are passed explicitly: CMake caches them, env changes are ignored later.
cmake .. \
    -DCMAKE_BUILD_TYPE=Release \
    -DCMAKE_INSTALL_PREFIX=/usr \
    -DCMAKE_C_FLAGS="$CFLAGS" \
    -DCMAKE_CXX_FLAGS="$CXXFLAGS" \
    -DCMAKE_CXX_STANDARD_LIBRARIES="-lwayland-client -lwayland-egl" \
    -DCMAKE_C_FLAGS_RELEASE="-DNDEBUG" \
    -DCMAKE_CXX_FLAGS_RELEASE="-DNDEBUG" \
    -DSAILFISHOS=ON \
    -DBUILD_SHARED_LIBS=OFF \
    -DUSE_GLES2=ON \
    -DBUILD_RECORDER=OFF \
    -DUSE_WIIUSE=OFF \
    -DUSE_SYSTEM_ENET=OFF \
    -DUSE_IPV6=ON \
    -DNO_SHADERC=ON \
    -DCHECK_ASSETS=ON
cmake --build . %{?_smp_mflags}

%install
rm -rf %{buildroot}
cd build-sfos
DESTDIR=%{buildroot} cmake --install .
cd ..
strip %{buildroot}%{_bindir}/supertuxkart

# bundled static libs only - drop anything the subprojects installed
rm -rf %{buildroot}%{_prefix}/lib %{buildroot}%{_libdir} %{buildroot}%{_includedir}
rm -rf %{buildroot}%{_datadir}/metainfo
rm -f  %{buildroot}%{_datadir}/%{name}/data/po/.gitattributes \
       %{buildroot}%{_datadir}/%{name}/data/po/.gitignore \
       %{buildroot}%{_datadir}/%{name}/data/po/update*.py \
       %{buildroot}%{_datadir}/%{name}/data/po/*.pot \
       %{buildroot}%{_datadir}/%{name}/data/optimize_data.sh

rm -rf %{buildroot}%{_datadir}/icons/hicolor
install -d %{buildroot}%{_datadir}/icons/hicolor/scalable/apps/
install -pm644 %{SOURCE2} %{buildroot}%{_datadir}/icons/hicolor/scalable/apps/
for size in 86 108 128 172 256; do
sailfish_svg2png -z 1.0 -f rgba -s 1 1 1 1 1 1 ${size} %{buildroot}%{_datadir}/icons/hicolor/scalable/apps/ %{buildroot}%{_datadir}/icons/hicolor/${size}x${size}/apps/
done

desktop-file-edit  \
  --set-key=Exec --set-value="/usr/bin/supertuxkart --no-console-log --log=4" \
  --set-key=X-Nemo-Application-Type --set-value=generic \
  --remove-key=PrefersNonDefaultGPU \
  %{buildroot}%{_datadir}/applications/supertuxkart.desktop
# Sensors: sensorfw D-Bus (com.nokia.SensorService) for tilt steering
printf '\n[X-Sailjail]\nOrganizationName=%{orgname}\nApplicationName=%{appname}\nPermissions=Audio;Internet;Sensors\n' \
  >> %{buildroot}%{_datadir}/applications/supertuxkart.desktop

%files
%license COPYING
%{_bindir}/supertuxkart
%{_datadir}/applications/supertuxkart.desktop
%{_datadir}/icons/hicolor/*/apps/*

%files data
%{_datadir}/%{name}
