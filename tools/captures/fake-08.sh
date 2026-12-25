# shellcheck shell=bash
# The emulator, built for a PC by its own Makefile, with the cartridge its repository carries.
# packages: make g++ pkg-config libsdl2-dev xvfb imagemagick libgl1-mesa-dri
make --quiet sdl2 CXX="g++ -include cstdint" > "$HOME/build.log" 2>&1 || { tail -n 30 "$HOME/build.log"; false; }
mkdir -p "$HOME/p8carts"
cp carts/ld45.p8 "$HOME/p8carts/"
start 3 ./platform/SDL2Desktop/FAKE08
snap 1
stop
