// common.hlsli - conventions shared by every shader of the project (see docs/CONVENTIONS.md).
// Space:   world space is LEFT-handed, +Y up, +X right, +Z forward.
// Matrices: row-major, ROW vectors: clip = mul(float4(position, 1), worldViewProj). C++ stores DirectXMath matrices as they are (no transpose).
// Colour:  shaders output LINEAR colour. The scene writes into a float picture before the grade; shaders/post.hlsl grades it onto the
//          back buffer, which is written through an sRGB view.
// KEEP IN SYNC: src/render/ShaderCompiler.cpp compiles every shader with D3DCOMPILE_PACK_MATRIX_ROW_MAJOR; this pragma says the same thing in the source.
#pragma pack_matrix(row_major)
// WHY off: X4000 ("potentially uninitialized variable") names every function that returns early, 35 of them, and all of those return on
// every path. The price: a variable set on one path only is not pointed out either.
#pragma warning(disable : 4000)
