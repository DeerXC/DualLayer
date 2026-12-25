#include "render/Image.h"

#include <windows.h>

#include <wincodec.h>
#include <wrl/client.h>

#include <utility>

namespace dl
{

namespace
{

// COM for the time of one read. WHY not once at start: only the pictures here and the sound (sound/Sound.cpp, for its own life) use COM, and pictures
// are read at load time only. A thread that already has COM in the other mode (RPC_E_CHANGED_MODE) can still use WIC; it is then not ours to
// close.
class ComScope
{
  public:
    ComScope() : m_hr(CoInitializeEx(nullptr, COINIT_MULTITHREADED))
    {
    }
    ~ComScope()
    {
        if (SUCCEEDED(m_hr))
        {
            CoUninitialize();
        }
    }
    bool Usable() const
    {
        return SUCCEEDED(m_hr) || m_hr == RPC_E_CHANGED_MODE;
    }
    ComScope(const ComScope&) = delete;
    ComScope& operator=(const ComScope&) = delete;

  private:
    HRESULT m_hr;
};

std::wstring Wide(const char* utf8)
{
    const int n = MultiByteToWideChar(CP_UTF8, 0, utf8, -1, nullptr, 0);
    std::wstring out(n > 0 ? static_cast<std::size_t>(n) : 1u, L'\0');
    if (n > 0)
    {
        MultiByteToWideChar(CP_UTF8, 0, utf8, -1, out.data(), n);
    }
    out.resize(out.size() - 1); // without the terminating zero the count included
    return out;
}

} // namespace

bool ReadImage(const char* path, Image& out, std::string& error)
{
    using Microsoft::WRL::ComPtr;
    out = Image{};
    const ComScope com;
    if (!com.Usable())
    {
        error = "COM could not be started";
        return false;
    }
    ComPtr<IWICImagingFactory> factory;
    HRESULT hr = CoCreateInstance(CLSID_WICImagingFactory, nullptr, CLSCTX_INPROC_SERVER, IID_PPV_ARGS(&factory));
    ComPtr<IWICBitmapDecoder> decoder;
    if (SUCCEEDED(hr))
    {
        hr = factory->CreateDecoderFromFilename(Wide(path).c_str(), nullptr, GENERIC_READ, WICDecodeMetadataCacheOnDemand,
                                                &decoder);
        if (FAILED(hr))
        {
            error = std::string("cannot read ") + path;
            return false;
        }
    }
    ComPtr<IWICBitmapFrameDecode> frame;
    ComPtr<IWICFormatConverter> converter;
    if (SUCCEEDED(hr))
    {
        hr = decoder->GetFrame(0, &frame);
    }
    if (SUCCEEDED(hr))
    {
        hr = factory->CreateFormatConverter(&converter);
    }
    if (SUCCEEDED(hr))
    {
        // grey, RGB, with or without alpha, 8 or 16 bits: all of it to 8-bit RGBA (alpha 255 where the file has none)
        hr = converter->Initialize(frame.Get(), GUID_WICPixelFormat32bppRGBA, WICBitmapDitherTypeNone, nullptr, 0.0,
                                   WICBitmapPaletteTypeCustom);
    }
    UINT width = 0;
    UINT height = 0;
    if (SUCCEEDED(hr))
    {
        hr = converter->GetSize(&width, &height);
    }
    if (SUCCEEDED(hr) && (width == 0 || height == 0 || width > 16384 || height > 16384))
    {
        error = std::string(path) + " has a size the game does not take";
        return false;
    }
    if (SUCCEEDED(hr))
    {
        out.width = width;
        out.height = height;
        out.rgba.resize(static_cast<std::size_t>(width) * height * 4u);
        hr = converter->CopyPixels(nullptr, width * 4u, static_cast<UINT>(out.rgba.size()), out.rgba.data());
    }
    if (FAILED(hr))
    {
        out = Image{};
        error = std::string(path) + " could not be decoded (HRESULT " + std::to_string(static_cast<unsigned>(hr)) + ")";
        return false;
    }
    return true;
}

bool WriteImage(const char* path, const Image& image, std::string& error)
{
    using Microsoft::WRL::ComPtr;
    if (image.Empty() || image.rgba.size() != static_cast<std::size_t>(image.width) * image.height * 4u)
    {
        error = "the picture is empty";
        return false;
    }
    const ComScope com;
    if (!com.Usable())
    {
        error = "COM could not be started";
        return false;
    }
    ComPtr<IWICImagingFactory> factory;
    HRESULT hr = CoCreateInstance(CLSID_WICImagingFactory, nullptr, CLSCTX_INPROC_SERVER, IID_PPV_ARGS(&factory));
    ComPtr<IWICStream> stream;
    if (SUCCEEDED(hr))
    {
        hr = factory->CreateStream(&stream);
    }
    if (SUCCEEDED(hr))
    {
        hr = stream->InitializeFromFilename(Wide(path).c_str(), GENERIC_WRITE);
    }
    ComPtr<IWICBitmapEncoder> encoder;
    if (SUCCEEDED(hr))
    {
        hr = factory->CreateEncoder(GUID_ContainerFormatPng, nullptr, &encoder);
    }
    if (SUCCEEDED(hr))
    {
        hr = encoder->Initialize(stream.Get(), WICBitmapEncoderNoCache);
    }
    ComPtr<IWICBitmapFrameEncode> frame;
    if (SUCCEEDED(hr))
    {
        hr = encoder->CreateNewFrame(&frame, nullptr);
    }
    if (SUCCEEDED(hr))
    {
        hr = frame->Initialize(nullptr);
    }
    if (SUCCEEDED(hr))
    {
        hr = frame->SetSize(image.width, image.height);
    }
    // the PNG encoder's own order is BGRA: the red and the blue byte of each pixel change places
    WICPixelFormatGUID format = GUID_WICPixelFormat32bppBGRA;
    if (SUCCEEDED(hr))
    {
        hr = frame->SetPixelFormat(&format);
    }
    if (SUCCEEDED(hr) && format != GUID_WICPixelFormat32bppBGRA)
    {
        hr = E_FAIL; // an encoder that wants another order would need a converter
    }
    std::vector<std::uint8_t> bgra(image.rgba);
    for (std::size_t i = 0; i + 3 < bgra.size(); i += 4)
    {
        std::swap(bgra[i], bgra[i + 2]);
    }
    if (SUCCEEDED(hr))
    {
        hr = frame->WritePixels(image.height, image.width * 4u, static_cast<UINT>(bgra.size()), bgra.data());
    }
    if (SUCCEEDED(hr))
    {
        hr = frame->Commit();
    }
    if (SUCCEEDED(hr))
    {
        hr = encoder->Commit();
    }
    if (FAILED(hr))
    {
        error = std::string(path) + " could not be written (HRESULT " + std::to_string(static_cast<unsigned>(hr)) + ")";
        return false;
    }
    return true;
}

} // namespace dl
