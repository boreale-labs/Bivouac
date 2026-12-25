# shellcheck shell=bash
# The manager, built for a PC by its own meson.build: a stand-in answers in place of the system module, with made-up clocks and games.
# packages: meson ninja-build pkg-config g++ libglfw3-dev libglm-dev xvfb xdotool imagemagick libgl1-mesa-dri
cd manager || exit
meson setup build > /dev/null
ninja -C build --quiet
export BOREALIS_THEME=DARK
start 4 ./build/sys-clk-manager
snap 1
keys Left Down Down
snap 2
keys Down
snap 3
stop
