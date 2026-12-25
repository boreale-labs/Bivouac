# shellcheck shell=bash
# Its own tool for its screens (tools/ui-preview), which draws them on a PC with no game and no console.
# packages: clang zlib1g-dev libvulkan1 mesa-vulkan-drivers xvfb
mkdir -p build
bash tools/ui-preview/build-controllers.sh > "$HOME/build.log" 2>&1 || { tail -n 30 "$HOME/build.log"; false; }
cd build/ui-preview/controllers || exit
cp ctl51-settings-section.png "$OUT/1.png"
cp ctl51-add-controller.png "$OUT/2.png"
