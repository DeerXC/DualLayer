// PhotoTargets.h - where the live photos are drawn and kept (docs/DESIGN.md 12.1, 3.13).
// Why:       a photo shows its moment as the props are now, so the game draws it, and draws it again when they change.
//            One photo at a time is drawn (scene/PhotoQueue.h picks which), so the working pictures are shared: a
//            float picture of 512 x 512 with its depth, and copies of both for the water's reflections. Its own copies
//            keep the water's copy of the screen (render/ModelsWater.cpp) at the screen's size; drawing a photo through
//            that one would make it again at 512 x 512 and once more for the next frame. Each photo keeps only its
//            graded result.
// Use:       Begin (the picture and depth bound and cleared, the viewport 512 x 512); the scene drawn as for the
//            screen, with the lighting of the photo's moment; CopyForReflections before the water, which reads
//            ReflectColour and ReflectDepth; Grade into the photo's own texture (shaders/photo.hlsl). Photo(i) is what
//            the album, the hand and the viewfinder sample. Drawing the scene into it waits for the session's wiring.
// State:     Begin and Grade set the targets, the viewport, the shaders and what they read, and leave them set: the
//            caller saves and restores its own (render/StateGuard.h), as for any pass.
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

    /// The shared pictures, `count` photos and the grade's shaders (shaders/photo.hlsl, ripple.hlsl VSMain). False,
    /// logged, when any of them cannot be made: nothing is kept then.
    bool Create(ID3D11Device* device, int count);
    void Release();

    /// Everything made again on `device`, as many photos as before (after a lost device: the old textures are gone).
    /// Every photo is blank then: the caller resets its PhotoQueue (scene/PhotoQueue.h Reset), so all are drawn
    /// again. False, logged, as Create.
    bool Remake(ID3D11Device* device)
    {
        const int count = Count(); // read before Create releases the old photos
        return Create(device, count);
    }

    bool Ready() const
    {
        return m_gradeShader != nullptr;
    }
    int Count() const
    {
        return static_cast<int>(m_photos.size());
    }

    /// The picture and its depth bound as the target and cleared (to `clear`, the colour behind everything; depth to
    /// 1), and the viewport set to the photo.
    void Begin(ID3D11DeviceContext* context, const float clear[4]);

    /// The picture and depth so far copied for the water to read (ReflectColour, ReflectDepth).
    void CopyForReflections(ID3D11DeviceContext* context);
    ID3D11ShaderResourceView* ReflectColour() const
    {
        return m_reflectColourView.Get();
    }
    ID3D11ShaderResourceView* ReflectDepth() const
    {
        return m_reflectDepthView.Get();
    }
    /// The depth of the picture as a texture (the halos and the rain read it, as on the screen).
    ID3D11ShaderResourceView* Depth() const
    {
        return m_depthShaderView.Get();
    }

    /// The picture graded into photo `photo` (render/PhotoLook.h), then the photo's mips made. The picture is unbound
    /// from the pixel shader after, so the next Begin can bind it as a target, and no target is left bound.
    void Grade(ID3D11DeviceContext* context, int photo, const PhotoConstants& constants);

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

    Microsoft::WRL::ComPtr<ID3D11Texture2D> m_picture;
    Microsoft::WRL::ComPtr<ID3D11RenderTargetView> m_pictureView;
    Microsoft::WRL::ComPtr<ID3D11ShaderResourceView> m_pictureShaderView;
    Microsoft::WRL::ComPtr<ID3D11Texture2D> m_depth;
    Microsoft::WRL::ComPtr<ID3D11DepthStencilView> m_depthView;
    Microsoft::WRL::ComPtr<ID3D11ShaderResourceView> m_depthShaderView;
    Microsoft::WRL::ComPtr<ID3D11Texture2D> m_reflectColour;
    Microsoft::WRL::ComPtr<ID3D11ShaderResourceView> m_reflectColourView;
    Microsoft::WRL::ComPtr<ID3D11Texture2D> m_reflectDepth;
    Microsoft::WRL::ComPtr<ID3D11ShaderResourceView> m_reflectDepthView;
    std::vector<Kept> m_photos;
    Microsoft::WRL::ComPtr<ID3D11VertexShader> m_vertexShader;
    Microsoft::WRL::ComPtr<ID3D11PixelShader> m_gradeShader;
    Microsoft::WRL::ComPtr<ID3D11Buffer> m_constants;
    Microsoft::WRL::ComPtr<ID3D11RasterizerState> m_noCull;
};

/// --photo-test: a device of its own (no window), the photo targets made (and made again, as after a lost device),
/// two plain pictures graded with the default look (the config's [photo] may tune a step to 0), read back and checked
/// against what shaders/photo.hlsli does to them (the print's black, the corners darker, the light warmer than the
/// dark). 0 when every check holds, 1 otherwise (logs/dual.log).
int RunPhotoTest();

} // namespace dl
