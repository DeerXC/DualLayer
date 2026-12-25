// Overlay.h - draws an OverlayBatch (render/OverlayBatch.h) over the finished picture: flat, see-through rectangles,
// text and pictures in screen pixels, for the prompts, the notebook, the map and the photos.
// Owns:      the shaders (shaders/overlay.hlsl), the input layout, one dynamic vertex buffer of
//            OverlayBatch::kMaxVertices, the blend state (alpha), the rasterizer state (no culling), the depth state
//            (no test, no write), the sampler, and the pictures read from files (render/TextureCache.h: sRGB, with mips).
// Pictures:  the batch names them. A name given to SetPicture is a texture of the game (a live photo); every other name
//            is a file, read at its first Draw. A file that cannot be read is a plain card, and the log says so once.
// Letters:   data/font.png (tools/font/atlas.py), a distance field read by Init, which then gives OverlayBatch::SetSmooth its advances. Without the
//            file, or when its list is of other glyphs than the program (a warning), the letters are dots, and shapes and text read a white texel.
// Draws:     one call for each run of the batch (OverlayBatch::Runs), in order; shapes and text have a pixel shader of their own (PSText).
// Order:     drawn last in the frame, after the models and their passes, into the bound back buffer.
// State:     Draw sets everything it needs and, at the end, puts back the default blend, depth and rasterizer states,
//            so the next pass of the next frame starts from the defaults.
// Colour:    the batch holds sRGB colours; they are converted to linear when they are copied (the back buffer view is
//            sRGB). A picture's sRGB view gives linear light too, so it is shown with the colours of its file.
// Lost device: Shutdown forgets every picture. A file is read again at its next Draw; the game calls SetPicture again
//            with the textures it made on the new device.
// Threading: main thread only.
#pragma once

#include "render/OverlayBatch.h"
#include "render/TextureCache.h"

#include <d3d11_1.h>
#include <wrl/client.h>

#include <string>
#include <vector>

namespace dl
{

class Overlay
{
  public:
    /// Returns false (and logs why) if the shader does not compile or a resource cannot be created; nothing is left
    /// half-made.
    bool Init(ID3D11Device* device);
    void Shutdown();
    /// F5: compiles shaders/overlay.hlsl again; when it does not compile the old shaders stay and the result is false.
    bool ReloadShaders(ID3D11Device* device);

    /// The texture `view` (an sRGB view, better with mips) is drawn wherever a batch names `name`; a second call replaces
    /// it, nullptr takes it away. The overlay holds a reference, and the content may change from frame to frame.
    void SetPicture(const std::string& name, ID3D11ShaderResourceView* view);

    /// The file of a picture has been written anew: the next Draw with it reads it again.
    void ForgetPicture(const std::string& path)
    {
        m_files.Forget(path);
    }

    /// `width` and `height`: the size of the bound render target in pixels.
    void Draw(ID3D11DeviceContext* context, const OverlayBatch& batch, int width, int height);

  private:
    /// The shaders and the input layout of shaders/overlay.hlsl into the four (left empty when one fails).
    static bool BuildShaders(ID3D11Device* device, Microsoft::WRL::ComPtr<ID3D11VertexShader>& vertexShader,
                             Microsoft::WRL::ComPtr<ID3D11PixelShader>& pixelShader,
                             Microsoft::WRL::ComPtr<ID3D11PixelShader>& textShader,
                             Microsoft::WRL::ComPtr<ID3D11InputLayout>& inputLayout);

    /// The texture of a name in a batch: the letters (or the white texel) for "", nullptr for a file that cannot be read.
    ID3D11ShaderResourceView* PictureOf(const std::string& name);

    struct NamedPicture
    {
        std::string name;
        Microsoft::WRL::ComPtr<ID3D11ShaderResourceView> view;
    };

    Microsoft::WRL::ComPtr<ID3D11VertexShader> m_vertexShader;
    Microsoft::WRL::ComPtr<ID3D11PixelShader> m_pixelShader; ///< of the pictures
    Microsoft::WRL::ComPtr<ID3D11PixelShader> m_textShader;  ///< of the shapes and the text
    Microsoft::WRL::ComPtr<ID3D11InputLayout> m_inputLayout;
    Microsoft::WRL::ComPtr<ID3D11Buffer> m_vertexBuffer;
    Microsoft::WRL::ComPtr<ID3D11BlendState> m_blendState;
    Microsoft::WRL::ComPtr<ID3D11RasterizerState> m_rasterizerState;
    Microsoft::WRL::ComPtr<ID3D11DepthStencilState> m_depthState;
    Microsoft::WRL::ComPtr<ID3D11SamplerState> m_sampler;
    Microsoft::WRL::ComPtr<ID3D11ShaderResourceView> m_letters; ///< the atlas of the letters, null: they are dots
    TextureCache m_files;                 ///< the pictures read from files, and the white texel
    std::vector<NamedPicture> m_pictures; ///< the textures of the game (SetPicture)
};

/// --overlay-test: a page with pictures, shapes and text drawn without a window on a device of its own, and once more on a
/// second device, as after a lost one; read back and checked (order, colours, small sizes, a missing file), and written to
/// logs/overlay_test.png. 0 when every check holds, 1 otherwise (logs/dual.log).
int RunOverlayTest();

} // namespace dl
