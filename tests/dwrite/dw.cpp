// dw <fontfile> <samples.tsv> <out.png> <glyphs.txt> <px>
#define UNICODE
#include <windows.h>
#include <d2d1.h>
#include <dwrite_3.h>
#include <wincodec.h>
#include <wrl/client.h>
#include <string>
#include <vector>
#include <fstream>
#include <cstdio>
#pragma comment(lib,"d2d1")
#pragma comment(lib,"dwrite")
#pragma comment(lib,"windowscodecs")
#pragma comment(lib,"ole32")
using Microsoft::WRL::ComPtr; using namespace std;
#define CK(x) do{ if(getenv("DBG"))printf("L%d\n",__LINE__); HRESULT h=(x); if(FAILED(h)){printf("FAIL %s line %d hr=%08lx\n",#x,__LINE__,h); exit(1);} }while(0)
wstring W(const string&s){int n=MultiByteToWideChar(65001,0,s.c_str(),(int)s.size(),0,0);wstring w(n,0);MultiByteToWideChar(65001,0,s.c_str(),(int)s.size(),&w[0],n);return w;}
struct R:IDWriteTextRenderer{ FILE*f; IDWriteFontFace*ours=nullptr; IDWriteFontCollection*col=nullptr;
 STDMETHODIMP QueryInterface(REFIID i,void**p){ if(i==__uuidof(IUnknown)||i==__uuidof(IDWritePixelSnapping)||i==__uuidof(IDWriteTextRenderer)){*p=this;return S_OK;} *p=0; return E_NOINTERFACE;} STDMETHODIMP_(ULONG)AddRef(){return 1;} STDMETHODIMP_(ULONG)Release(){return 1;}
 STDMETHODIMP IsPixelSnappingDisabled(void*,BOOL*b){*b=TRUE;return S_OK;} STDMETHODIMP GetCurrentTransform(void*,DWRITE_MATRIX*m){*m={1,0,0,1,0,0};return S_OK;} STDMETHODIMP GetPixelsPerDip(void*,FLOAT*p){*p=1;return S_OK;}
 STDMETHODIMP DrawGlyphRun(void*,FLOAT x,FLOAT y,DWRITE_MEASURING_MODE,DWRITE_GLYPH_RUN const*g,DWRITE_GLYPH_RUN_DESCRIPTION const*,IUnknown*){
  ComPtr<IDWriteFont> fo; bool our=col&&SUCCEEDED(col->GetFontFromFontFace(g->fontFace,&fo)); 
  fprintf(f," %s%s",our?"":"FALLBACK",g->bidiLevel&1?"R[":"L["); for(UINT i=0;i<g->glyphCount;i++)fprintf(f,"%u:%.1f ",g->glyphIndices[i],g->glyphAdvances?g->glyphAdvances[i]:0.f); fprintf(f,"]"); return S_OK;}
 STDMETHODIMP DrawUnderline(void*,FLOAT,FLOAT,DWRITE_UNDERLINE const*,IUnknown*){return S_OK;} STDMETHODIMP DrawStrikethrough(void*,FLOAT,FLOAT,DWRITE_STRIKETHROUGH const*,IUnknown*){return S_OK;} STDMETHODIMP DrawInlineObject(void*,FLOAT,FLOAT,IDWriteInlineObject*,BOOL,BOOL,IUnknown*){return S_OK;} };
int wmain(int c,wchar_t**v){ setvbuf(stdout,0,_IONBF,0); CoInitializeEx(0,COINIT_MULTITHREADED);
 ComPtr<IDWriteFactory5> F; CK(DWriteCreateFactory(DWRITE_FACTORY_TYPE_ISOLATED,__uuidof(IDWriteFactory5),(IUnknown**)F.GetAddressOf()));
 float px=_wtof(v[5]);
 ComPtr<IDWriteFontFile> file; CK(F->CreateFontFileReference(v[1],0,&file)); BOOL sup;DWRITE_FONT_FILE_TYPE ft;DWRITE_FONT_FACE_TYPE fc;UINT32 n; CK(file->Analyze(&sup,&ft,&fc,&n)); printf("supported=%d filetype=%d facetype=%d faces=%u\n",sup,ft,fc,n);
 ComPtr<IDWriteFontSetBuilder1> b; CK(F->CreateFontSetBuilder(&b)); CK(b->AddFontFile(file.Get())); ComPtr<IDWriteFontSet> set; CK(b->CreateFontSet(&set)); ComPtr<IDWriteFontCollection1> col; CK(F->CreateFontCollectionFromFontSet(set.Get(),&col));
 ComPtr<IDWriteFontFamily1> fam; CK(col->GetFontFamily(0,&fam)); ComPtr<IDWriteLocalizedStrings> nm; fam->GetFamilyNames(&nm); wchar_t name[200]; nm->GetString(0,name,200); ComPtr<IDWriteFont> font; CK(fam->GetFont(0,&font)); DWRITE_FONT_METRICS m; font->GetMetrics(&m);
 printf("family=%ls families=%u upm=%u asc=%u desc=%u gap=%d lineheight/em=%.4f\n",name,col->GetFontFamilyCount(),m.designUnitsPerEm,m.ascent,m.descent,m.lineGap,(m.ascent+m.descent+m.lineGap)/(double)m.designUnitsPerEm);
 vector<pair<string,wstring>> S; {ifstream in(v[2],ios::binary);string l;while(getline(in,l)){auto t=l.find('\t');S.push_back({l.substr(0,t),W(l.substr(t+1))});}}
 ComPtr<IDWriteTextFormat> tf,lab; CK(F->CreateTextFormat(name,col.Get(),font->GetWeight(),DWRITE_FONT_STYLE_NORMAL,DWRITE_FONT_STRETCH_NORMAL,px,L"en-us",&tf)); tf->SetWordWrapping(DWRITE_WORD_WRAPPING_NO_WRAP);
 CK(F->CreateTextFormat(L"Arial",0,DWRITE_FONT_WEIGHT_NORMAL,DWRITE_FONT_STYLE_NORMAL,DWRITE_FONT_STRETCH_NORMAL,13,L"en-us",&lab));
 float row=px*1.75f; UINT Wd=(UINT)(px*32+110),H=(UINT)(row*S.size()+10);
 ComPtr<IWICImagingFactory> wic; CK(CoCreateInstance(CLSID_WICImagingFactory,0,CLSCTX_INPROC,IID_PPV_ARGS(&wic))); ComPtr<IWICBitmap> bmp; CK(wic->CreateBitmap(Wd,H,GUID_WICPixelFormat32bppPBGRA,WICBitmapCacheOnLoad,&bmp));
 ComPtr<ID2D1Factory> d2; CK(D2D1CreateFactory(D2D1_FACTORY_TYPE_SINGLE_THREADED,d2.GetAddressOf())); ComPtr<ID2D1RenderTarget> rt; CK(d2->CreateWicBitmapRenderTarget(bmp.Get(),D2D1::RenderTargetProperties(),&rt)); ComPtr<ID2D1SolidColorBrush> br,ln; rt->CreateSolidColorBrush(D2D1::ColorF(0),&br); rt->CreateSolidColorBrush(D2D1::ColorF(0xff8888),&ln);
 FILE*g=_wfopen(v[4],L"w"); rt->BeginDraw(); rt->Clear(D2D1::ColorF(0xffffff)); R r; r.f=g; r.col=col.Get();
 float y=5; for(auto&s:S){ wstring L=W(s.first); rt->DrawText(L.c_str(),(UINT)L.size(),lab.Get(),D2D1::RectF(4,y+px*.3f,110,y+row),br.Get()); ComPtr<IDWriteTextLayout> tl; CK(F->CreateTextLayout(s.second.c_str(),(UINT)s.second.size(),tf.Get(),Wd-115.f,row,&tl)); DWRITE_TEXT_METRICS tm; tl->GetMetrics(&tm); DWRITE_LINE_METRICS lm[4]; UINT cnt; tl->GetLineMetrics(lm,4,&cnt); DWRITE_OVERHANG_METRICS oh; 
  fprintf(g,"%s\theight=%.3f base=%.3f\t",s.first.c_str(),lm[0].height/px,lm[0].baseline/px); tl->Draw(0,&r,0,0); fprintf(g,"\n");
  rt->DrawTextLayout({110,y+px*.25f},tl.Get(),br.Get()); y+=row; rt->DrawLine({0,y},{(float)Wd,y},ln.Get(),.5f);} CK(rt->EndDraw()); fclose(g);
 ComPtr<IWICStream> st; wic->CreateStream(&st); CK(st->InitializeFromFilename(v[3],GENERIC_WRITE)); ComPtr<IWICBitmapEncoder> en; wic->CreateEncoder(GUID_ContainerFormatPng,0,&en); en->Initialize(st.Get(),WICBitmapEncoderNoCache); ComPtr<IWICBitmapFrameEncode> fr; en->CreateNewFrame(&fr,0); fr->Initialize(0); fr->SetSize(Wd,H); WICPixelFormatGUID pf=GUID_WICPixelFormat24bppBGR; fr->SetPixelFormat(&pf); CK(fr->WriteSource(bmp.Get(),0)); fr->Commit(); en->Commit(); fflush(stdout); return 0;}
