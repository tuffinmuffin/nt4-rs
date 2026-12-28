Three internal ntcore headers, copied unchanged from allwpilib tag
v2027.1-1.0-beta (commit 3a04a9104501d41c2ea4faf74c307eb6f95d2d0f), so
`../oracle.cpp` can call ntcore's decoders in the pyntcore 2027.1.0b1 wheel:

- `net/WireDecoder.hpp` (ntcore/src/main/native/cpp/net/WireDecoder.hpp)
- `net/MessageHandler.hpp` (ntcore/src/main/native/cpp/net/MessageHandler.hpp)
- `PubSubOptions.hpp` (ntcore/src/main/native/cpp/PubSubOptions.hpp)

They are under WPILib's BSD license; see `LICENSE-WPILIB.md`. Update them with
the pyntcore version the oracle is built against.
