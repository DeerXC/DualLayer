// PhotoTargets.h - the live photos: the textures they are kept in and the grade that prints them (docs/DESIGN.md 12.1, 3.13).
// Why:       a photo shows its moment as the props are now, so the game draws it, and draws it again when they change. One photo
//            at a time is drawn (scene/PhotoQueue.h picks which), into a picture that all share (Models::DrawPhoto); each photo keeps
//            only its graded result.
// Use:       Grade (that picture into the photo's own texture, shaders/photo.hlsl); Photo(i) is what the album, the hand and the
//            viewfinder sample. app/TownSessionPhotos.cpp does both.
// State:     Grade sets the target, the viewport, the shaders and what they read, and leaves them set: the caller saves and
//            restores its own (render/StateGuard.h), as for any pass.
// Owns:      the textures, views, the grade's shaders, its constant buffer and a rasterizer state. Main thread only.
#pragma once

#ifndef NOMINMAX
#define NOMINMAX
#endif
#ifndef WIN32_LEAN_AND_MEAN
#define WIN32_LEAN_AND_MEAN
#endif
#include <d3d11.h>
#include <wrl/client.h>

#include "render/PhotoLook.h"

#include <vector>

namespace dl
{

class PhotoTargets
{
  public:
    static constexpr unsigned kSize = 512; ///< a photo is square, this many pixels a side (DESIGN 12.1)

    /// `count` photos, blank until graded, and the grade's shaders (shaders/photo.hlsl, ripple.hlsl VSMain). False,
    /// logged, when any of them cannot be made: nothing is kept then.
    bool Create(ID3D11Device* device, int count);
    void Release();

    bool Ready() const
    {
        return m_gradeShader != nullptr;
    }
    int Count() const
    {
        return static_cast<int>(m_photos.size());
    }

    /// `picture` (kSize a side, linear, not graded) printed into photo `photo` (render/PhotoLook.h), then the photo's mips made.
    /// No target is left bound.
    void Grade(ID3D11DeviceContext* context, int photo, ID3D11ShaderResourceView* picture, const PhotoConstants& constants);

    /// Photo `photo` to sample (sRGB, 512 x 512 with its mips down to 1 x 1); nullptr when there is no such photo.
    ID3D11ShaderResourceView* Photo(int photo) const;

    /// The texture of photo `photo` (the photo test reads it back); nullptr when there is none.
    ID3D11Texture2D* PhotoTexture(int photo) const;

  private:
    struct Kept
    {
        Microsoft::WRL::ComPtr<ID3D11Texture2D> texture;
        Microsoft::WRL::ComPtr<ID3D11RenderTargetView> renderView;
        Microsoft::WRL::ComPtr<ID3D11ShaderResourceView> shaderView;
    };

    std::vector<Kept> m_photos;
    Microsoft::WRL::ComPtr<ID3D11VertexShader> m_vertexShader;
    Microsoft::WRL::ComPtr<ID3D11PixelShader> m_gradeShader;
    Microsoft::WRL::ComPtr<ID3D11Buffer> m_constants;
    Microsoft::WRL::ComPtr<ID3D11RasterizerState> m_noCull;
};

/// --photo-test: a device of its own (no window), the photos made, two plain pictures graded with the default look (the config's [photo] may tune a step to 0), read back and checked
/// against what shaders/photo.hlsli does to them (the print's black, the corners darker, the light warmer than the
/// dark). 0 when every check holds, 1 otherwise (logs/dual.log).
int RunPhotoTest();

} // namespace dl
