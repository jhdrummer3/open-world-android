# Open World for Android

Primary owners: Carol Weeks and Joshua Hildebrand.

An accessible driving and life game for blind and sighted players.
Start with $50,000 minimum cash ($50,467.49 after starter grant), your own SkyRunner Prop Plane, a full-size kitchen with a Coffee Pot and Fridge and a Biometric Fingerprint Smart Lock on every home front door, Mall & grocery shopping, Fighting & Combat, and 160 seamless constant stereo soundscapes & realistic effects.
It is the Android version of [Open World](https://github.com/sona-groop/open-world).

## Install

1. On your phone, download OpenWorld.apk from the [latest release](../../releases/latest).
2. Open the file. If Android asks, allow your browser to install apps.
3. Open the game called Open World. It needs Android 8 or newer.

The Help screen in the game explains how to play.

## Build

    cd android && nix-shell sdk.nix --run ./build.sh

This makes android/build/OpenWorld.apk. Updates only install over an older copy if they are signed with the same key, which is not in this repository.

## Test

    tests/run.sh

## License

GNU AGPL version 3 or later. Sound credits are in www/sounds/SOURCES.md.
