// PhotoTargets.cpp - the live photos' pictures and their grade (render/PhotoTargets.h; docs/DESIGN.md 12.1).
#include "render/PhotoTargets.h"

#include "core/Log.h"
#include "render/GpuDebug.h"
#include "render/ShaderCompiler.h"

#include <algorithm>
#include <cmath>
#include <cstdint>
#include <cstdlib>
#include <utility>

using Microsoft::WRL::ComPtr;

namespace dl
{
namespace
{

// KEEP IN SYNC: kPictureFormat of src/render/ModelsInternal.h (the scene's shaders write this float picture; that
// header is for the files of Models only)
constexpr DXGI_FORMAT kPhotoPictureFormat = DXGI_FORMAT_R16G16B16A16_FLOAT;
// the depth of the screen and of the ripple's layers (docs/CONVENTIONS.md): typeless, so it can also be read as R32
constexpr DXGI_FORMAT kDepthTexture = DXGI_FORMAT_R32_TYPELESS;
// a photo as it is shown: eight bits, sRGB (the grade writes linear light through the sRGB view)
constexpr DXGI_FORMAT kPhotoFormat = DXGI_FORMAT_R8G8B8A8_UNORM_SRGB;

D3D11_TEXTURE2D_DESC Square(DXGI_FORMAT format, UINT bind)
{
    D3D11_TEXTURE2D_DESC d{};
    d.Width = PhotoTargets::kSize;
    d.Height = PhotoTargets::kSize;
    d.MipLevels = 1;
    d.ArraySize = 1;
    d.Format = format;
    d.SampleDesc.Count = 1;
    d.Usage = D3D11_USAGE_DEFAULT;
    d.BindFlags = bind;
    return d;
}

/// A shader view of a typeless depth texture, read as R32_FLOAT.
HRESULT DepthReadView(ID3D11Device* device, ID3D11Texture2D* texture, ComPtr<ID3D11ShaderResourceView>& out)
{
    D3D11_SHADER_RESOURCE_VIEW_DESC read{};
    read.Format = DXGI_FORMAT_R32_FLOAT;
    read.ViewDimension = D3D11_SRV_DIMENSION_TEXTURE2D;
    read.Texture2D.MipLevels = 1;
    return device->CreateShaderResourceView(texture, &read, &out);
}

} // namespace

bool PhotoTargets::Create(ID3D11Device* device, int count)
{
    Release();
    const auto fail = [this](const char* what, HRESULT hr)
    {
        DL_LOG_ERROR("Photo", "%s could not be made (0x%08X)", what, static_cast<unsigned>(hr));
        Release();
        return false;
    };
    const UINT drawnBind = D3D11_BIND_RENDER_TARGET | D3D11_BIND_SHADER_RESOURCE;
    const D3D11_TEXTURE2D_DESC drawn = Square(kPhotoPictureFormat, drawnBind);
    const D3D11_TEXTURE2D_DESC depth = Square(kDepthTexture, D3D11_BIND_DEPTH_STENCIL | D3D11_BIND_SHADER_RESOURCE);
    const D3D11_TEXTURE2D_DESC copy = Square(kPhotoPictureFormat, D3D11_BIND_SHADER_RESOURCE);
    const D3D11_TEXTURE2D_DESC depthCopy = Square(kDepthTexture, D3D11_BIND_SHADER_RESOURCE);
    // a kept photo has its whole chain of mips (10, to 1 x 1), made after each grade: shown small in the hand or the
    // album, it is read from the level of its size, where one level would shimmer as it moves
    D3D11_TEXTURE2D_DESC kept = Square(kPhotoFormat, drawnBind);
    kept.MipLevels = 0;
    kept.MiscFlags = D3D11_RESOURCE_MISC_GENERATE_MIPS;
    HRESULT hr = device->CreateTexture2D(&drawn, nullptr, &m_picture);
    if (SUCCEEDED(hr))
    {
        hr = device->CreateRenderTargetView(m_picture.Get(), nullptr, &m_pictureView);
    }
    if (SUCCEEDED(hr))
    {
        hr = device->CreateShaderResourceView(m_picture.Get(), nullptr, &m_pictureShaderView);
    }
    if (FAILED(hr))
    {
        return fail("the photo's picture", hr);
    }
    hr = device->CreateTexture2D(&depth, nullptr, &m_depth);
    if (SUCCEEDED(hr))
    {
        D3D11_DEPTH_STENCIL_VIEW_DESC write{};
        write.Format = DXGI_FORMAT_D32_FLOAT;
        write.ViewDimension = D3D11_DSV_DIMENSION_TEXTURE2D;
        hr = device->CreateDepthStencilView(m_depth.Get(), &write, &m_depthView);
    }
    if (SUCCEEDED(hr))
    {
        hr = DepthReadView(device, m_depth.Get(), m_depthShaderView);
    }
    if (FAILED(hr))
    {
        return fail("the photo's depth", hr);
    }
    hr = device->CreateTexture2D(&copy, nullptr, &m_reflectColour);
    if (SUCCEEDED(hr))
    {
        hr = device->CreateShaderResourceView(m_reflectColour.Get(), nullptr, &m_reflectColourView);
    }
    if (SUCCEEDED(hr))
    {
        hr = device->CreateTexture2D(&depthCopy, nullptr, &m_reflectDepth);
    }
    if (SUCCEEDED(hr))
    {
        hr = DepthReadView(device, m_reflectDepth.Get(), m_reflectDepthView);
    }
    if (FAILED(hr))
    {
        return fail("the photo's copies for the water", hr);
    }
    m_photos.resize(static_cast<std::size_t>(std::max(count, 0)));
    for (Kept& p : m_photos)
    {
        hr = device->CreateTexture2D(&kept, nullptr, &p.texture);
        if (SUCCEEDED(hr))
        {
            hr = device->CreateRenderTargetView(p.texture.Get(), nullptr, &p.renderView);
        }
        if (SUCCEEDED(hr))
        {
            hr = device->CreateShaderResourceView(p.texture.Get(), nullptr, &p.shaderView);
        }
        if (FAILED(hr))
        {
            return fail("a photo", hr);
        }
        SetDebugName(p.texture.Get(), "Photo.Kept");
    }
    D3D11_BUFFER_DESC cb{};
    cb.ByteWidth = sizeof(PhotoConstants);
    cb.Usage = D3D11_USAGE_DEFAULT;
    cb.BindFlags = D3D11_BIND_CONSTANT_BUFFER;
    hr = device->CreateBuffer(&cb, nullptr, &m_constants);
    if (FAILED(hr))
    {
        return fail("the photo's constants", hr);
    }
    D3D11_RASTERIZER_DESC rs{};
    rs.FillMode = D3D11_FILL_SOLID;
    rs.CullMode = D3D11_CULL_NONE; // the winding of the one triangle can never hide it
    rs.DepthClipEnable = TRUE;
    hr = device->CreateRasterizerState(&rs, &m_noCull);
    if (FAILED(hr))
    {
        return fail("the photo's rasterizer state", hr);
    }
    ComPtr<ID3DBlob> vs;
    ComPtr<ID3DBlob> ps;
    if (!CompileShader("shaders/ripple.hlsl", "VSMain", "vs_5_0", vs, "Photo") ||
        !CompileShader("shaders/photo.hlsl", "PSPhoto", "ps_5_0", ps, "Photo"))
    {
        Release();
        return false;
    }
    hr = device->CreateVertexShader(vs->GetBufferPointer(), vs->GetBufferSize(), nullptr, &m_vertexShader);
    ComPtr<ID3D11PixelShader> grade;
    if (SUCCEEDED(hr))
    {
        hr = device->CreatePixelShader(ps->GetBufferPointer(), ps->GetBufferSize(), nullptr, &grade);
    }
    if (FAILED(hr))
    {
        return fail("the photo's shaders", hr);
    }
    m_gradeShader = grade; // last: Ready() says all of the above is there
    SetDebugName(m_picture.Get(), "Photo.Picture");
    SetDebugName(m_depth.Get(), "Photo.Depth");
    SetDebugName(m_reflectColour.Get(), "Photo.Reflect.Colour");
    SetDebugName(m_reflectDepth.Get(), "Photo.Reflect.Depth");
    DL_LOG_INFO("Photo", "%d photos of %u x %u", count, kSize, kSize);
    return true;
}

void PhotoTargets::Release()
{
    m_gradeShader.Reset();
    m_vertexShader.Reset();
    m_constants.Reset();
    m_noCull.Reset();
    m_photos.clear();
    m_reflectDepthView.Reset();
    m_reflectDepth.Reset();
    m_reflectColourView.Reset();
    m_reflectColour.Reset();
    m_depthShaderView.Reset();
    m_depthView.Reset();
    m_depth.Reset();
    m_pictureShaderView.Reset();
    m_pictureView.Reset();
    m_picture.Reset();
}

void PhotoTargets::Begin(ID3D11DeviceContext* context, const float clear[4])
{
    if (!Ready())
    {
        return;
    }
    ID3D11RenderTargetView* target = m_pictureView.Get();
    context->OMSetRenderTargets(1, &target, m_depthView.Get());
    context->ClearRenderTargetView(target, clear);
    context->ClearDepthStencilView(m_depthView.Get(), D3D11_CLEAR_DEPTH, 1.0f, 0);
    const D3D11_VIEWPORT viewport{0.0f, 0.0f, static_cast<float>(kSize), static_cast<float>(kSize), 0.0f, 1.0f};
    context->RSSetViewports(1, &viewport);
}

void PhotoTargets::CopyForReflections(ID3D11DeviceContext* context)
{
    if (!Ready())
    {
        return;
    }
    context->CopyResource(m_reflectColour.Get(), m_picture.Get());
    context->CopyResource(m_reflectDepth.Get(), m_depth.Get());
}

void PhotoTargets::Grade(ID3D11DeviceContext* context, int photo, const PhotoConstants& constants)
{
    if (!Ready() || photo < 0 || photo >= Count())
    {
        return;
    }
    context->UpdateSubresource(m_constants.Get(), 0, nullptr, &constants, 0, 0);
    // the picture is read, so it is no target now
    ID3D11RenderTargetView* target = m_photos[static_cast<std::size_t>(photo)].renderView.Get();
    context->OMSetRenderTargets(1, &target, nullptr);
    context->OMSetBlendState(nullptr, nullptr, 0xffffffff);
    context->OMSetDepthStencilState(nullptr, 0);
    const D3D11_VIEWPORT viewport{0.0f, 0.0f, static_cast<float>(kSize), static_cast<float>(kSize), 0.0f, 1.0f};
    context->RSSetViewports(1, &viewport);
    context->RSSetState(m_noCull.Get());
    context->IASetInputLayout(nullptr); // the vertex shader makes the three corners from SV_VertexID
    context->IASetPrimitiveTopology(D3D11_PRIMITIVE_TOPOLOGY_TRIANGLELIST);
    context->VSSetShader(m_vertexShader.Get(), nullptr, 0);
    context->PSSetShader(m_gradeShader.Get(), nullptr, 0);
    ID3D11Buffer* buffer = m_constants.Get();
    context->PSSetConstantBuffers(0, 1, &buffer);
    ID3D11ShaderResourceView* picture = m_pictureShaderView.Get();
    context->PSSetShaderResources(0, 1, &picture);
    context->Draw(3, 0);
    ID3D11ShaderResourceView* none = nullptr;
    context->PSSetShaderResources(0, 1, &none);
    // the photo is no target while its mips are made from it
    context->OMSetRenderTargets(0, nullptr, nullptr);
    context->GenerateMips(m_photos[static_cast<std::size_t>(photo)].shaderView.Get());
}

ID3D11ShaderResourceView* PhotoTargets::Photo(int photo) const
{
    return photo >= 0 && photo < Count() ? m_photos[static_cast<std::size_t>(photo)].shaderView.Get() : nullptr;
}

ID3D11Texture2D* PhotoTargets::PhotoTexture(int photo) const
{
    return photo >= 0 && photo < Count() ? m_photos[static_cast<std::size_t>(photo)].texture.Get() : nullptr;
}

// ---------------------------------------------------------------------------------------------------------------------
// --photo-test

namespace
{

/// The sRGB byte of a linear value (the photo's texture stores this).
int SrgbByte(float linear)
{
    const float c = std::clamp(linear, 0.0f, 1.0f);
    const float s = c <= 0.0031308f ? 12.92f * c : 1.055f * std::pow(c, 1.0f / 2.4f) - 0.055f;
    return static_cast<int>(std::lround(s * 255.0f));
}

struct Pixel
{
    int r, g, b;
};

/// Photo `photo` read back through a staging copy: the pixels at `points` (x, y pairs) of mip level `mip`.
bool ReadBack(ID3D11Device* device, ID3D11DeviceContext* context, ID3D11Texture2D* texture, UINT mip,
              const std::vector<std::pair<int, int>>& points, std::vector<Pixel>& out)
{
    D3D11_TEXTURE2D_DESC d{};
    texture->GetDesc(&d);
    d.Usage = D3D11_USAGE_STAGING;
    d.BindFlags = 0;
    d.CPUAccessFlags = D3D11_CPU_ACCESS_READ;
    d.MiscFlags = 0; // a staging copy makes no mips
    ComPtr<ID3D11Texture2D> staging;
    if (FAILED(device->CreateTexture2D(&d, nullptr, &staging)))
    {
        return false;
    }
    context->CopyResource(staging.Get(), texture);
    D3D11_MAPPED_SUBRESOURCE mapped{};
    if (FAILED(context->Map(staging.Get(), mip, D3D11_MAP_READ, 0, &mapped)))
    {
        return false;
    }
    out.clear();
    for (const auto& [x, y] : points)
    {
        const auto* base = static_cast<const std::uint8_t*>(mapped.pData);
        const std::uint8_t* p = base + static_cast<std::size_t>(y) * mapped.RowPitch + static_cast<std::size_t>(x) * 4;
        out.push_back({p[0], p[1], p[2]});
    }
    context->Unmap(staging.Get(), mip);
    return true;
}

} // namespace

int RunPhotoTest()
{
    ComPtr<ID3D11Device> device;
    ComPtr<ID3D11DeviceContext> context;
    const D3D_FEATURE_LEVEL levels[] = {D3D_FEATURE_LEVEL_11_0};
    // a debug build asks for the debug layer, as the game's own device does (render/Device.cpp), so a misuse of
    // Direct3D by the photo pass is reported below; without the Graphics Tools the test goes on without it
    UINT flags = 0;
#if defined(_DEBUG)
    flags |= D3D11_CREATE_DEVICE_DEBUG;
#endif
    HRESULT hr = D3D11CreateDevice(nullptr, D3D_DRIVER_TYPE_HARDWARE, nullptr, flags, levels, 1, D3D11_SDK_VERSION,
                                   &device, nullptr, &context);
    if (FAILED(hr) && flags != 0)
    {
        DL_LOG_WARN("Photo", "photo test: the D3D11 debug layer is not available (0x%08X)", static_cast<unsigned>(hr));
        flags = 0;
        hr = D3D11CreateDevice(nullptr, D3D_DRIVER_TYPE_HARDWARE, nullptr, flags, levels, 1, D3D11_SDK_VERSION,
                               &device, nullptr, &context);
    }
    if (FAILED(hr))
    {
        hr = D3D11CreateDevice(nullptr, D3D_DRIVER_TYPE_WARP, nullptr, flags, levels, 1, D3D11_SDK_VERSION, &device,
                               nullptr, &context);
    }
    if (FAILED(hr))
    {
        DL_LOG_ERROR("Photo", "photo test: no Direct3D 11 device (0x%08X)", static_cast<unsigned>(hr));
        return 1;
    }
    PhotoTargets photos;
    if (!photos.Create(device.Get(), 2))
    {
        return 1;
    }
    // a plain grade (exposure 1, the knee above every value, contrast and saturation 1): the picture reaches the
    // photo's look as it is, so what is read back is the look alone
    GradeConstants plain{};
    for (int layer = 0; layer < 2; ++layer)
    {
        plain.moment[layer * 2][0] = 1.0f;
        plain.moment[layer * 2][1] = 4.0f;
        plain.moment[layer * 2][2] = 1.0f;
        plain.moment[layer * 2][3] = 1.0f;
    }
    // the defaults of PhotoLookSettings, whatever [photo] is tuned to: the checks below need a warmth and a vignette
    // above 0, and a tuning of 0 is a fair choice of look
    const PhotoLookSettings look;
    const PhotoConstants constants = PhotoConstantsOf(plain, look);
    const float black[4] = {0.0f, 0.0f, 0.0f, 1.0f};
    const float light[4] = {0.8f, 0.8f, 0.8f, 1.0f};
    photos.Begin(context.Get(), black);
    photos.Grade(context.Get(), 0, constants);
    photos.Begin(context.Get(), light);
    photos.CopyForReflections(context.Get());
    photos.Grade(context.Get(), 1, constants);
    // made again, as after a lost device: the same number of photos, ready, and both graded anew, so what is read
    // back below is what the remade targets hold. The old first photo is held here, so a new one cannot take its
    // address: a different texture after Remake is one made again, not one kept
    const ComPtr<ID3D11Texture2D> before = photos.PhotoTexture(0);
    if (!photos.Remake(device.Get()) || photos.Count() != 2 || !photos.Ready() ||
        photos.PhotoTexture(0) == before.Get())
    {
        DL_LOG_ERROR("Photo", "photo test: the photo targets could not be made again with their 2 photos");
        return 1;
    }
    photos.Begin(context.Get(), black);
    photos.Grade(context.Get(), 0, constants);
    photos.Begin(context.Get(), light);
    photos.Grade(context.Get(), 1, constants);
    const int mid = static_cast<int>(PhotoTargets::kSize / 2);
    const std::vector<std::pair<int, int>> points = {{mid, mid}, {0, 0}};
    std::vector<Pixel> dark;
    std::vector<Pixel> lit;
    std::vector<Pixel> smallest; // the last mip, 1 x 1: the mean of the photo
    UINT lastMip = 0;            // each mip half the one before, so the last is kSize halved down to 1 (9 for 512)
    for (unsigned side = PhotoTargets::kSize; side > 1; side /= 2)
    {
        ++lastMip;
    }
    if (!ReadBack(device.Get(), context.Get(), photos.PhotoTexture(0), 0, points, dark) ||
        !ReadBack(device.Get(), context.Get(), photos.PhotoTexture(1), 0, points, lit) ||
        !ReadBack(device.Get(), context.Get(), photos.PhotoTexture(1), lastMip, {{0, 0}}, smallest))
    {
        DL_LOG_ERROR("Photo", "photo test: the photos could not be read back");
        return 1;
    }
    int failed = 0;
    const auto check = [&failed](bool ok, const char* what)
    {
        if (!ok)
        {
            DL_LOG_ERROR("Photo", "photo test: %s", what);
            ++failed;
        }
    };
    const int lift = SrgbByte(look.lift);
    check(std::abs(dark[0].r - lift) <= 1 && std::abs(dark[0].g - lift) <= 1 && std::abs(dark[0].b - lift) <= 1,
          "a black picture prints the black of the default look's lift");
    check(std::abs(dark[1].g - lift) <= 1, "a black corner prints the same black");
    check(lit[0].r > lit[0].g && lit[0].g > lit[0].b, "a light grey turns warm (red over green over blue)");
    check(lit[1].g < lit[0].g, "a corner is darker than the centre");
    check(smallest[0].g > lit[1].g && smallest[0].g < lit[0].g, "the 1 x 1 mip lies between the corner and the centre");
    // the ordered dither runs: the light grey graded again with a strong dither (the game's is kGradeDither, under one
    // step of eight bits, too small to read) spreads the four pixels of one 2 x 2 cell, which are one value without it
    GradeConstants dithered = plain;
    dithered.screen[0] = 0.05f;
    photos.Begin(context.Get(), light);
    photos.Grade(context.Get(), 1, PhotoConstantsOf(dithered, look));
    std::vector<Pixel> cell;
    const std::vector<std::pair<int, int>> cellPoints = {{mid, mid}, {mid + 1, mid}, {mid, mid + 1}, {mid + 1, mid + 1}};
    if (!ReadBack(device.Get(), context.Get(), photos.PhotoTexture(1), 0, cellPoints, cell))
    {
        DL_LOG_ERROR("Photo", "photo test: the dithered photo could not be read back");
        return 1;
    }
    int lowest = 255;
    int highest = 0;
    for (const Pixel& p : cell)
    {
        lowest = std::min(lowest, static_cast<int>(p.g));
        highest = std::max(highest, static_cast<int>(p.g));
    }
    check(highest - lowest >= 3, "a strong dither spreads a 2 x 2 cell of one grey");
    // the debug layer's errors, when it is on: each logged, and any one fails the test
    ComPtr<ID3D11InfoQueue> queue;
    if (flags != 0 && SUCCEEDED(device.As(&queue)))
    {
        int errors = 0;
        for (UINT64 i = 0; i < queue->GetNumStoredMessages(); ++i)
        {
            SIZE_T size = 0;
            queue->GetMessage(i, nullptr, &size);
            std::vector<char> bytes(size);
            auto* message = reinterpret_cast<D3D11_MESSAGE*>(bytes.data());
            if (SUCCEEDED(queue->GetMessage(i, message, &size)) && message->Severity <= D3D11_MESSAGE_SEVERITY_ERROR)
            {
                DL_LOG_ERROR("Photo", "photo test: debug layer: %s", message->pDescription);
                ++errors;
            }
        }
        check(errors == 0, "the debug layer reports no error");
    }
    DL_LOG_INFO("Photo",
                "photo test: black (%d %d %d), light centre (%d %d %d), corner (%d %d %d), 1 x 1 mip %d, dither spread "
                "%d: %s",
                dark[0].r, dark[0].g, dark[0].b, lit[0].r, lit[0].g, lit[0].b, lit[1].r, lit[1].g, lit[1].b,
                smallest[0].g, highest - lowest, failed == 0 ? "all hold" : "a check failed");
    return failed == 0 ? 0 : 1;
}

} // namespace dl
