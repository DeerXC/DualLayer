// OverlayTest.cpp - --overlay-test (render/Overlay.h RunOverlayTest): one page of the overlay drawn without a window and read
// back. What the pure tests (tests/test_overlay.cpp) cannot see is checked here: that a picture reaches the screen with the
// colours of its file, that a small size is an average in linear light, that the draw calls keep the order of the batch,
// that a missing file is the plain card, and that a second device gives the same page after the first is lost.
#ifndef NOMINMAX
#define NOMINMAX
#endif
#ifndef WIN32_LEAN_AND_MEAN
#define WIN32_LEAN_AND_MEAN
#endif
#include "render/Overlay.h"

#include "core/Log.h"
#include "render/Image.h"

#include <algorithm>
#include <cmath>
#include <cstdint>
#include <cstdlib>
#include <memory>

using Microsoft::WRL::ComPtr;

namespace dl
{

namespace
{

constexpr int kPageWidth = 640;
constexpr int kPageHeight = 360;
constexpr char kOpaqueFile[] = "data/test/checker.png"; // 64 x 64
constexpr char kCutFile[] = "data/test/leaf.png";       // 128 x 128, clear round the leaf
constexpr char kMissingFile[] = "data/test/no_such_picture.png";
constexpr char kMadeName[] = "test:made"; // the texture of 2 x 2 texels given to SetPicture

// where the things of the page lie, in its pixels
constexpr int kChecker = 40;     // the left and top of the picture at its own size
constexpr int kSmallLeft = 300;  // ... of the same picture four pixels wide
constexpr int kMadeLeft = 340;   // ... of the made texture, 100 pixels wide
constexpr int kHalfLeft = 480;   // ... of the made texture's white corner at half alpha, 100 pixels wide
constexpr int kLowerTop = 200;   // the top of the lower row
constexpr int kMissingLeft = 40; // ... in it the missing picture, 100 pixels wide
constexpr int kLeafLeft = 200;   // ... and the leaf, 128 pixels wide

float ToLinear(int byte)
{
    const float c = static_cast<float>(byte) / 255.0f;
    return c <= 0.04045f ? c / 12.92f : std::pow((c + 0.055f) / 1.055f, 2.4f);
}

int ToByte(float linear)
{
    const float s = linear <= 0.0031308f ? 12.92f * linear : 1.055f * std::pow(linear, 1.0f / 2.4f) - 0.055f;
    return static_cast<int>(std::lround(s * 255.0f));
}

/// Whether the pixel (x, y) of `image` is (r, g, b) to within `apart` steps of 255.
bool Is(const Image& image, int x, int y, int r, int g, int b, int apart = 1)
{
    const std::uint8_t* p = image.rgba.data() + (static_cast<std::size_t>(y) * image.width + static_cast<std::size_t>(x)) * 4;
    return std::abs(p[0] - r) <= apart && std::abs(p[1] - g) <= apart && std::abs(p[2] - b) <= apart;
}

void BuildPage(OverlayBatch& batch)
{
    const float checker = static_cast<float>(kChecker);
    const float lower = static_cast<float>(kLowerTop);
    batch.AddRect(0.0f, 0.0f, static_cast<float>(kPageWidth), static_cast<float>(kPageHeight), {0.0f, 0.0f, 0.0f, 1.0f});
    // a photo: its white paper, the picture on it, text over the picture's lower half
    batch.AddRect(checker - 8.0f, checker - 8.0f, 80.0f, 100.0f, {1.0f, 1.0f, 1.0f, 1.0f});
    batch.AddPicture(checker, checker, 64.0f, 64.0f, kOpaqueFile);
    batch.AddRect(checker + 8.0f, checker + 40.0f, 48.0f, 16.0f, {1.0f, 0.0f, 0.0f, 1.0f});
    batch.AddText(checker + 12.0f, checker + 44.0f, 1.0f, "TEXT", {1.0f, 1.0f, 1.0f, 1.0f});
    batch.AddPicture(static_cast<float>(kSmallLeft), checker, 4.0f, 4.0f, kOpaqueFile);
    batch.AddPicture(static_cast<float>(kMadeLeft), checker, 100.0f, 100.0f, kMadeName);
    batch.AddPicture(static_cast<float>(kHalfLeft), checker, 100.0f, 100.0f, kMadeName, {1.0f, 1.0f, 1.0f, 0.5f},
                     {0.75f, 0.75f, 0.75f, 0.75f}); // one place of the picture everywhere: the middle of its last texel
    batch.AddPicture(static_cast<float>(kMissingLeft), lower, 100.0f, 100.0f, kMissingFile);
    batch.AddRect(static_cast<float>(kLeafLeft), lower, 128.0f, 128.0f, {0.0f, 0.0f, 1.0f, 1.0f});
    batch.AddPicture(static_cast<float>(kLeafLeft), lower, 128.0f, 128.0f, kCutFile);
}

ComPtr<ID3D11Device> MakeDevice(ComPtr<ID3D11DeviceContext>& context)
{
    UINT flags = 0;
#if defined(_DEBUG)
    flags = D3D11_CREATE_DEVICE_DEBUG; // a wrong use of Direct3D is reported, as in the game (render/Device.cpp)
#endif
    // the graphics card with the debug layer, without it (no Graphics Tools), then the software device
    const struct
    {
        D3D_DRIVER_TYPE type;
        UINT flags;
    } tries[] = {{D3D_DRIVER_TYPE_HARDWARE, flags}, {D3D_DRIVER_TYPE_HARDWARE, 0}, {D3D_DRIVER_TYPE_WARP, 0}};
    const D3D_FEATURE_LEVEL level = D3D_FEATURE_LEVEL_11_0;
    ComPtr<ID3D11Device> device;
    for (const auto& t : tries)
    {
        if (SUCCEEDED(D3D11CreateDevice(nullptr, t.type, nullptr, t.flags, &level, 1, D3D11_SDK_VERSION, &device, nullptr,
                                        &context)))
        {
            return device;
        }
    }
    return nullptr;
}

/// A texture of the game: 2 x 2 texels, red, green over blue, white.
ComPtr<ID3D11ShaderResourceView> MakeTexture(ID3D11Device* device)
{
    const std::uint8_t texels[] = {255, 0, 0, 255, 0, 255, 0, 255, 0, 0, 255, 255, 255, 255, 255, 255};
    const CD3D11_TEXTURE2D_DESC desc(DXGI_FORMAT_R8G8B8A8_UNORM_SRGB, 2, 2, 1, 1);
    const D3D11_SUBRESOURCE_DATA data{texels, 8, 0};
    ComPtr<ID3D11Texture2D> texture;
    ComPtr<ID3D11ShaderResourceView> view;
    if (SUCCEEDED(device->CreateTexture2D(&desc, &data, &texture)))
    {
        device->CreateShaderResourceView(texture.Get(), nullptr, &view);
    }
    return view;
}

/// The page on a new device with everything of the overlay made for it, read back into `out`.
bool DrawPage(Overlay& overlay, const OverlayBatch& batch, Image& out)
{
    ComPtr<ID3D11DeviceContext> context;
    const ComPtr<ID3D11Device> device = MakeDevice(context);
    if (!device || !overlay.Init(device.Get()))
    {
        return false;
    }
    overlay.SetPicture(kMadeName, MakeTexture(device.Get()).Get());
    // written through an sRGB view, as the back buffer of the game is
    CD3D11_TEXTURE2D_DESC desc(DXGI_FORMAT_R8G8B8A8_UNORM_SRGB, kPageWidth, kPageHeight, 1, 1, D3D11_BIND_RENDER_TARGET);
    ComPtr<ID3D11Texture2D> page;
    ComPtr<ID3D11RenderTargetView> target;
    ComPtr<ID3D11Texture2D> staging;
    HRESULT hr = device->CreateTexture2D(&desc, nullptr, &page);
    if (SUCCEEDED(hr))
    {
        hr = device->CreateRenderTargetView(page.Get(), nullptr, &target);
    }
    desc.BindFlags = 0;
    desc.Usage = D3D11_USAGE_STAGING;
    desc.CPUAccessFlags = D3D11_CPU_ACCESS_READ;
    if (SUCCEEDED(hr))
    {
        hr = device->CreateTexture2D(&desc, nullptr, &staging);
    }
    if (FAILED(hr))
    {
        return false;
    }
    context->OMSetRenderTargets(1, target.GetAddressOf(), nullptr);
    const CD3D11_VIEWPORT viewport(0.0f, 0.0f, static_cast<float>(kPageWidth), static_cast<float>(kPageHeight));
    context->RSSetViewports(1, &viewport);
    overlay.Draw(context.Get(), batch, kPageWidth, kPageHeight);
    context->CopyResource(staging.Get(), page.Get());
    D3D11_MAPPED_SUBRESOURCE mapped{};
    if (FAILED(context->Map(staging.Get(), 0, D3D11_MAP_READ, 0, &mapped)))
    {
        return false;
    }
    out.width = static_cast<std::uint32_t>(kPageWidth);
    out.height = static_cast<std::uint32_t>(kPageHeight);
    out.rgba.clear();
    for (int y = 0; y < kPageHeight; ++y)
    {
        const auto* row = static_cast<const std::uint8_t*>(mapped.pData) + static_cast<std::size_t>(y) * mapped.RowPitch;
        out.rgba.insert(out.rgba.end(), row, row + static_cast<std::size_t>(kPageWidth) * 4);
    }
    context->Unmap(staging.Get(), 0);
    return true;
}

} // namespace

int RunOverlayTest()
{
    const auto batch = std::make_unique<OverlayBatch>(); // too large for the stack
    BuildPage(*batch);
    Overlay overlay;
    Image page;
    Image again;
    Image file;
    std::string error;
    // the second DrawPage makes a new device and calls Init again with the same batch, as after a lost device
    if (!ReadImage(kOpaqueFile, file, error) || !DrawPage(overlay, *batch, page) || !DrawPage(overlay, *batch, again))
    {
        DL_LOG_ERROR("Overlay", "overlay test: the page could not be drawn %s", error.c_str());
        return 1;
    }
    int failed = 0;
    const auto check = [&failed](bool ok, const char* what)
    {
        if (!ok)
        {
            DL_LOG_ERROR("Overlay", "overlay test: %s", what);
            ++failed;
        }
    };
    // the picture at its own size over the paper: its upper half, which nothing covers, byte for byte the file's
    bool same = true;
    for (int y = 0; y < 32; ++y)
    {
        for (int x = 0; x < 64; ++x)
        {
            const std::uint8_t* p = file.rgba.data() + (static_cast<std::size_t>(y) * 64 + static_cast<std::size_t>(x)) * 4;
            same = same && Is(page, kChecker + x, kChecker + y, p[0], p[1], p[2]);
        }
    }
    check(same, "a picture at its own size has not the colours of its file");
    check(Is(page, kChecker - 4, kChecker - 4, 255, 255, 255), "the paper round a picture is not white");
    check(Is(page, kChecker + 10, kChecker + 42, 255, 0, 0), "a shape added after a picture does not lie over it");
    check(Is(page, kChecker + 12, kChecker + 44, 255, 255, 255), "text added after a picture does not lie over it");
    // four pixels for 64: each is the mean of 16 x 16 pixels, taken in linear light
    int apart = 0;
    for (int k = 0; k < 16; ++k)
    {
        float mean[3] = {};
        for (int q = 0; q < 256; ++q)
        {
            const int x = (k % 4) * 16 + q % 16;
            const int y = (k / 4) * 16 + q / 16;
            const std::uint8_t* p = file.rgba.data() + (static_cast<std::size_t>(y) * 64 + static_cast<std::size_t>(x)) * 4;
            for (int c = 0; c < 3; ++c)
            {
                mean[c] += ToLinear(p[c]) / 256.0f;
            }
        }
        const std::size_t row = static_cast<std::size_t>(kChecker + k / 4) * page.width;
        const std::uint8_t* seen = page.rgba.data() + (row + static_cast<std::size_t>(kSmallLeft + k % 4)) * 4;
        for (int c = 0; c < 3; ++c)
        {
            apart = std::max(apart, std::abs(seen[c] - ToByte(mean[c])));
        }
    }
    check(apart <= 3, "a small picture is not the mean of its pixels in linear light");
    check(Is(page, kMadeLeft + 5, kChecker + 5, 255, 0, 0) && Is(page, kMadeLeft + 95, kChecker + 5, 0, 255, 0) &&
              Is(page, kMadeLeft + 5, kChecker + 95, 0, 0, 255) && Is(page, kMadeLeft + 95, kChecker + 95, 255, 255, 255),
          "the corners of a texture of the game are not where they belong");
    check(Is(page, kHalfLeft + 50, kChecker + 50, 188, 188, 188), "white at half alpha over black is not half the light (188)");
    const auto byteOf = [](float srgb) { return static_cast<int>(std::lround(srgb * 255.0f)); };
    check(Is(page, kMissingLeft + 50, kLowerTop + 50, byteOf(kMissingPicture.r), byteOf(kMissingPicture.g), byteOf(kMissingPicture.b)),
          "a missing file is not the plain card");
    check(Is(page, kLeafLeft + 2, kLowerTop + 2, 0, 0, 255), "what is clear in a picture hides what lies under it");
    check(!Is(page, kLeafLeft + 64, kLowerTop + 64, 0, 0, 255, 20), "the leaf is not there");
    check(page.rgba == again.rgba, "a second device does not give the same page");
    if (!WriteImage("logs/overlay_test.png", page, error))
    {
        DL_LOG_WARN("Overlay", "overlay test: logs/overlay_test.png: %s", error.c_str());
    }
    DL_LOG_INFO("Overlay", "overlay test: %d draw calls, a small picture %d of 255 from the mean, %d check(s) failed",
                static_cast<int>(batch->Runs().size()), apart, failed);
    return failed == 0 ? 0 : 1;
}

} // namespace dl
