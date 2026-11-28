# SuperTuxKart for Sailfish OS

> **Branch `split-patches`:** same code as `main` / release 1.5-1, with the old
> patch 0003 split into three, so the output rotation can be dropped on its own
> once SDL handles it (e.g. SDL3 via sdl2compat):
>
> | Patch | Content |
> |---|---|
> | `0003` | Gyro steering and tilt speed control (QtSensors) |
> | `0004` | Landscape output (QtWayland content orientation + buffer transform) |
> | `0005` | First-run defaults (touch GUI, effects, 60 fps cap) |
>
> 0003 and 0005 do not need 0004: without it they apply with `--fuzz=0` and build.
> 0004 is stacked on 0003. The sensor code expects a landscape game in natural
> (portrait) device axes, like on Android; `STK_SFOS_ROTATION=270` flips them for
> the upside-down landscape. The applied result is identical to `main` except
> for that small helper. No new release was built from this branch.

[SuperTuxKart](https://supertuxkart.net) 1.5 packaged for Sailfish OS (aarch64),
playable in landscape with touch and tilt controls.

Based on the Chum packaging by **nephros**
(`sailfishos:chum:testing/supertuxkart`).
His two patches are included unchanged.

![Racing in landscape](screenshots/race.jpg)

## What this build adds

| | |
|---|---|
| **Crash fix** | STK no longer segfaults right after OpenGL initialisation on libhybris devices such as the Jolla Phone (see below). |
| **Landscape** | The game runs in landscape, menus and touch input included. |
| **Gyro steering** | Steer by tilting the phone (gyroscope). SDL2 has no sensors on Linux; they are read through QtSensors/sensorfw. |
| **Tilt speed control** | Tilt forward to accelerate and backward to brake (accelerometer). |
| **Defaults** | Touch race controls on, glow/bloom/light shafts/shadows on, 60 fps cap to save battery. |
| **Fixes** | User data directories are created properly; the sandbox gets the `Sensors` permission. |

## Screenshots

| | |
|---|---|
| ![Main menu](screenshots/main-menu.jpg) | ![Race setup](screenshots/race-setup.jpg) |
| Main menu in landscape | Race setup |
| ![Controls](screenshots/controls-options.jpg) | ![Touch device settings](screenshots/touch-settings.jpg) |
| Options → Controls → Touch Device | Gyroscope (steering) and Accelerometer (speed) |
| ![Pause: gyroscope](screenshots/pause-gyroscope.jpg) | ![Pause: steering wheel](screenshots/pause-steering-wheel.jpg) |
| Pause menu: gyro control | Pause menu: on-screen steering wheel |

## Install

Download the two RPMs from the
[releases](https://github.com/JimKnopfIoT/supertuxkart-sailfishos/releases)
(`supertuxkart-…aarch64.rpm` and `supertuxkart-data-…noarch.rpm`) and install them
as root, so missing dependencies (OpenAL, QtSensors sensorfw plugin) are pulled in:

    zypper in ./supertuxkart-1.5-*.aarch64.rpm ./supertuxkart-data-1.5-*.noarch.rpm

About 225 MB on the root partition are needed. On first start Sailfish OS asks for
the Audio, Internet and Sensors permissions.

**Tilt controls:** Options (wrench) → Controls → Touch Device:

- *Gyroscope (steering)*: steer by tilting the phone left/right.
- *Accelerometer (speed)*: tilt forward to accelerate, backward to brake. The
  angle at which you hold the phone when the race starts is neutral; 25° is
  full throttle/brake.
- *Auto acceleration (steering wheel)* only applies to the on-screen steering wheel.

The pause menu button switches between steering wheel, gyroscope and
gyroscope + accelerometer.

## Build

Requires the Sailfish OS Platform SDK (`mb2`) with an aarch64 target.

    MB2=/path/to/mb2 TARGET=SailfishOS-5.2.0.18-aarch64 ./build.sh

`build.sh` downloads the STK 1.5 sources and the low quality mobile assets
(checksums verified), applies the patches in the order of `rpm/supertuxkart.spec`
and runs `mb2 build`. The spec itself is OBS-ready (`%setup`/`%patch`).
A clean build takes about 8 minutes.

## The crash after OpenGL initialisation

On the Jolla Phone (Mali GPU) STK crashed with SIGSEGV in the driver thread
`mali-compiler` right after the GL context was created.

The Mali driver resolves its TLS descriptors through the libhybris bionic linker
(`/usr/lib64/libhybris/linker/q.so`). That resolver reads the bionic DTV slot at
`TPIDR_EL0 + 0x10`. The driver threads are glibc threads, though, and with glibc on
aarch64 this address is the start of the **main executable's static TLS block**.
STK's first TLS variable was `thread_local int g_thread_id = -1`, so the linker
dereferenced `0xffffffff`. Programs whose executable has no initialised TLS (most
Qt apps) read 0 there and survive, which is why only some programs are hit.

Patch 0001 places a zero-initialised, never written `thread_local` guard block at
TLS offset 0 and removes all initialised TLS (`.tdata`) from the executable.
Check after a build:

    readelf -S supertuxkart | grep -E 'tdata|tbss'        # only .tbss
    readelf -s supertuxkart | awk '$4=="TLS" && $3>0' | sort -k2 | head -1
    # -> stk_hybris_tls_guard at offset 0

The real fix belongs into libhybris; any SDL/GLES program with initialised
`thread_local` variables in the executable can be affected on such devices.

## Landscape

Lipstick only shows portrait windows. Patch 0004 sets SDL's QtWayland content
orientation hint to `landscape`, so lipstick configures a landscape window and
already delivers landscape touch coordinates. The GL buffer is resized to landscape
and handed over with `wl_surface_set_buffer_transform(WL_OUTPUT_TRANSFORM_90)`, which
lipstick rotates onto the portrait output.

Environment variables: `STK_SFOS_ROTATION=270` rotates the other way, `0` disables
landscape; `STK_SFOS_TOUCH_DEBUG=1` prints raw touch events to stderr.

## Tested on

- Jolla Phone, Sailfish OS 5.2.0.22
- Sony Xperia 10 III, Sailfish OS 5.2.0.22

The first-run defaults enable glow, bloom, light shafts and shadows. On slower
GPUs lower them in Options → Graphics; *Render resolution* has the biggest effect.

## Known limitations

- One fixed landscape direction, no automatic 180° flip.
- aarch64 only.

## License

The packaging and the patches are GPL-3.0-or-later, like SuperTuxKart itself
(see `LICENSE`). The game assets downloaded at build time are under their own
licenses (CC-BY, CC-BY-SA, Public Domain and others), see the SuperTuxKart project.

LLM assisted development
