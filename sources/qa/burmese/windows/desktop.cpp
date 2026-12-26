// Native desktop test. No installation, network, COM, .NET or external fonts.
//   zig c++ -target aarch64-windows-gnu -municode -std=c++17 -O2 -fno-exceptions
//       -fno-rtti -nostdlib++ desktop.cpp -lgdi32 -luser32 -o desktop.exe
//   desktop.exe --out C:\results C:\fonts\Sora-Regular.ttf C:\Burmese.ttf
//   desktop.exe --out C:\results --pixels 32 @files.txt > C:\desktop.log 2>&1
// UTF-8 manifest paths (one per line, no quoting) are relative to the working
// directory. Use a fresh process for each format. The private static and
// variable files have matching family names but can use different glyph IDs.
// Compile MSVC with /utf-8.
#define WIN32_LEAN_AND_MEAN
#define NOMINMAX
#include <windows.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <wchar.h>

static const WCHAR *const rows[] = {
    L"ကြယ်ရောင်",
    L"ကြယ်ရောင်",
    L"မင်္ဂလာပါ မြန်မာစာ ကျောင်း ကမ္ဘာ",
    L"ကေ ကြ င်္က က္က သင်္ဘော ဥက္ကဋ္ဌ သင်္ကြန်",
    L"ကြည့်ရှု ရွှဲ ရှူး မြှိုက် ငြှိမ်း ဘဲမြှီး",
    L"စက္ကန့်၂ အမိန့်ညွှန်ကြားချက် န့်ရွှံ့",
    L"ပေါ်ရှိ ပေါ်နှုံ ပေါ်ခြင်း ကြံ မြို့ ကျန်းမာရေး",
    L"ဉ ဉကု ဉစု ဉပု ဉစုံ ဉမှ ဉမျှ ဉမြန်",
    L"ခေါ်” ပေါ်’ ပေါ်% ပေါ်! ပေါ်) ဉ, ဉ]",
    L"Sora  ၀၁၂၃၄၅၆၇၈၉  0123456789"
};
static constexpr int lines = sizeof(rows)/sizeof(*rows);
static const WCHAR *outdir = L".";
static int pixels = 44, cases = 0, failures = 0;

struct Utf8 {
    char text[4096]{};
    explicit Utf8(const WCHAR *s) {
        WideCharToMultiByte(CP_UTF8, 0, s, -1, text, sizeof(text), nullptr, nullptr);
    }
};

static bool error(const char *detail) {
    printf("FAIL %s (last Win32 error %lu)\n", detail, GetLastError());
    return false;
}

static unsigned be16(const BYTE *p) { return (unsigned(p[0])<<8) | p[1]; }
static DWORD be32(const BYTE *p) { return (be16(p)<<16) | be16(p+2); }

// Read the legacy Windows family name and true weight, including style-linked
// static subfamilies such as Sora Burmese ExtraBold. Only single-face SFNTs.
struct File {
    BYTE *data = nullptr;
    DWORD length = 0;
    WCHAR family[LF_FACESIZE]{};
    int weight = 0;
    bool italic = false;
    ~File() { free(data); }
    const BYTE *table(const char *tag, DWORD &n) const {
        if (length < 12 || be16(data+4) > (length-12)/16) return nullptr;
        for (unsigned i=0; i<be16(data+4); ++i) {
            const BYTE *r = data+12+i*16;
            if (memcmp(r,tag,4)) continue;
            DWORD off = be32(r+8);
            n = be32(r+12);
            return off<=length && n<=length-off ? data+off : nullptr;
        }
        return nullptr;
    }
    bool load(const WCHAR *path) {
        HANDLE file = CreateFileW(path, GENERIC_READ, FILE_SHARE_READ, nullptr, OPEN_EXISTING, 0, nullptr);
        if (file==INVALID_HANDLE_VALUE) return error("open font");
        length=GetFileSize(file,nullptr);
        DWORD n=0;
        if (length>12 && length<=128*1024*1024) data=(BYTE*)malloc(length);
        bool ok=data && ReadFile(file,data,length,&n,nullptr) && n==length;
        CloseHandle(file);
        if (!ok) return error("read font");
        const BYTE *os=table("OS/2",n);
        if (!os || n<64) return error("OS/2");
        weight=be16(os+4);
        italic=(be16(os+62)&1)!=0;
        const BYTE *nt=table("name",n);
        if (!nt || n<6 || be16(nt+2)>(n-6)/12) return error("name");
        for (unsigned i=0; i<be16(nt+2); ++i) {
            const BYTE *r=nt+6+i*12;
            if (be16(r)!=3 || be16(r+4)!=0x409 || be16(r+6)!=1) continue;
            unsigned off=be16(nt+4)+be16(r+10), size=be16(r+8);
            if (off+size>n || size%2 || size/2>=LF_FACESIZE) return error("family length");
            for (unsigned j=0;j<size/2;++j) family[j]=(WCHAR)be16(nt+off+j*2);
            if (wcscmp(family,L"Sora") && wcsncmp(family,L"Sora ",5)) return error("unexpected family");
            printf("source family=\"%s\" weight=%d italic=%d bytes=%lu\n",
                   Utf8(family).text,weight,int(italic),length);
            return true;
        }
        return error("missing Windows family name");
    }
    bool matches(HDC dc) const {
        // Compare actual selected outline and layout bytes, not just a face
        // name. This also distinguishes a variable face from a regular static.
        DWORD n=0;
        const char *tags[]={"name","cmap","GSUB","GPOS",table("glyf",n)?"glyf":"CFF "};
        for (auto tag:tags) {
            DWORD id=0;
            memcpy(&id,tag,4);
            const BYTE *src=table(tag,n);
            DWORD actual=GetFontData(dc,id,0,nullptr,0);
            if (!src || !n || actual!=n) {
                printf("table %.4s expected=%lu actual=%lu\n",tag,n,actual);
                return error("font table length");
            }
            BYTE *copy=(BYTE*)malloc(n);
            bool ok=copy && GetFontData(dc,id,0,copy,n)==n && !memcmp(src,copy,n);
            free(copy);
            if (!ok) { printf("table %.4s\n",tag); return error("selected font bytes differ"); }
        }
        printf("selection name,cmap,GSUB,GPOS,%.4s byte-identical\n",tags[4]);
        return true;
    }
};

static LRESULT CALLBACK hostProc(HWND w, UINT msg, WPARAM wp, LPARAM lp) {
    if (msg==WM_CTLCOLOREDIT) {
        SetTextColor((HDC)wp,RGB(0,0,0));
        SetBkColor((HDC)wp,RGB(255,255,255));
        return (LRESULT)GetStockObject(WHITE_BRUSH);
    }
    return DefWindowProcW(w,msg,wp,lp);
}

struct Bounds {
    int left=INT_MAX, top=INT_MAX, right=-1, bottom=-1, ink=0;
    void add(int x,int y) {
        if (x<left) left=x;
        if (x>right) right=x;
        if (y<top) top=y;
        if (y>bottom) bottom=y;
        ++ink;
    }
};

// A real multiline EDIT paints to a DIB through WM_PRINTCLIENT. This supports
// a machine with no visible desktop and avoids sampling unrelated screen data.
struct Test {
    File file;
    HANDLE resource=nullptr;
    HDC dc=nullptr;
    HFONT font=nullptr;
    HBITMAP bitmap=nullptr;
    HWND host=nullptr, edit=nullptr;
    DWORD *bits=nullptr;
    int width=0, height=0, step=0, y0=0;
    ~Test() {
        if (host) DestroyWindow(host);
        if (dc) DeleteDC(dc);
        if (bitmap) DeleteObject(bitmap);
        if (font) DeleteObject(font);
        if (resource) RemoveFontMemResourceEx(resource);
    }
    Bounds ink(int y,int n) const {
        Bounds box;
        for (int j=y;j<y+n;++j) for (int i=0;i<width;++i)
            if ((bits[j*width+i]&0x00ff00)<0x00dc00) box.add(i,j-y);
        return box;
    }
    bool save(const WCHAR *path) const {
        // 8-bit grayscale BMP. Width is a multiple of four. Store bottom up.
        BITMAPINFOHEADER info{};
        info.biSize=sizeof(info); info.biWidth=width; info.biHeight=height;
        info.biPlanes=1; info.biBitCount=8; info.biSizeImage=width*height;
        RGBQUAD palette[256];
        for (int k=0;k<256;++k) palette[k]=RGBQUAD{BYTE(k),BYTE(k),BYTE(k),0};
        BITMAPFILEHEADER header{};
        header.bfType=0x4d42;
        header.bfOffBits=sizeof(header)+sizeof(info)+sizeof(palette);
        header.bfSize=header.bfOffBits+info.biSizeImage;
        BYTE *row=(BYTE*)malloc(width);
        FILE *fp=_wfopen(path,L"wb");
        bool ok=fp && row && fwrite(&header,sizeof(header),1,fp)==1 &&
            fwrite(&info,sizeof(info),1,fp)==1 && fwrite(palette,sizeof(palette),1,fp)==1;
        for (int j=height-1;ok && j>=0;--j) {
            for (int i=0;i<width;++i) row[i]=BYTE(bits[j*width+i]>>8);
            ok=fwrite(row,width,1,fp)==1;
        }
        free(row);
        if (fp && fclose(fp)) ok=false;
        if (!ok) return error("write BMP");
        printf("capture %s %dx%d\n",Utf8(path).text,width,height);
        return true;
    }
    bool run(const WCHAR *path, const WCHAR *capture) {
        if (!file.load(path)) return false;
        DWORD faces=0;
        resource=AddFontMemResourceEx(file.data,file.length,nullptr,&faces);
        if (!resource || !faces) return error("AddFontMemResourceEx");
        dc=CreateCompatibleDC(nullptr);
        if (!dc) return error("CreateCompatibleDC");
        font=CreateFontW(-pixels,0,0,0,file.weight,file.italic,FALSE,FALSE,
                         DEFAULT_CHARSET,OUT_TT_ONLY_PRECIS,CLIP_DEFAULT_PRECIS,
                         ANTIALIASED_QUALITY,DEFAULT_PITCH|FF_DONTCARE,file.family);
        if (!font || !SelectObject(dc,font)) return error("CreateFontW/SelectObject");
        WCHAR actual[LF_FACESIZE]{};
        TEXTMETRICW tm{};
        if (!GetTextFaceW(dc,LF_FACESIZE,actual) || !GetTextMetricsW(dc,&tm))
            return error("GetTextFaceW/GetTextMetricsW");
        printf("GDI face=\"%s\" weight=%ld italic=%d ascent=%ld descent=%ld height=%ld\n",
               Utf8(actual).text,tm.tmWeight,!!tm.tmItalic,tm.tmAscent,tm.tmDescent,tm.tmHeight);
        if (wcscmp(actual,file.family) || !!tm.tmItalic!=file.italic || tm.tmWeight!=file.weight)
            return error("substituted GDI face or style");
        if (!file.matches(dc)) return false;
        WCHAR text[1024]{};
        SIZE ext[lines]{};
        int len=0;
        for (int i=0;i<lines;++i) {
            int n=(int)wcslen(rows[i]);
            WORD glyphs[256];
            if (n>=256 || len+n+3>=1024) return error("sample length");
            if (GetGlyphIndicesW(dc,rows[i],n,glyphs,GGI_MARK_NONEXISTING_GLYPHS)!=(DWORD)n)
                return error("GetGlyphIndicesW");
            for (int j=0;j<n;++j) if (!glyphs[j] || glyphs[j]==0xffff) {
                printf("missing U+%04X\n",unsigned(rows[i][j]));
                return error("missing nominal glyph");
            }
            if (!GetTextExtentPoint32W(dc,rows[i],n,&ext[i]) || ext[i].cx<=0)
                return error("GDI text extent");
            if (ext[i].cx>width) width=ext[i].cx;
            if (i) {text[len++]='\r';text[len++]='\n';}
            memcpy(text+len,rows[i],n*sizeof(WCHAR));
            len+=n;
        }
        width=(width+pixels*4+3)&~3;
        height=tm.tmHeight*lines+pixels*2;
        if (width<=0 || width>8192 || height<=0 || height>4096) return error("layout size");
        HINSTANCE mod=GetModuleHandleW(nullptr);
        host=CreateWindowExW(0,L"SoraProofHost",L"",WS_POPUP,0,0,width,height,
                             nullptr,nullptr,mod,nullptr);
        if (!host) return error("CreateWindowExW host");
        edit=CreateWindowExW(0,L"EDIT",L"",WS_VISIBLE|WS_CHILD|ES_MULTILINE|
            ES_AUTOHSCROLL|ES_AUTOVSCROLL,0,0,width,height,host,(HMENU)1,mod,nullptr);
        if (!edit) return error("CreateWindowExW EDIT");
        SendMessageW(edit,WM_SETFONT,(WPARAM)font,0);
        if ((HFONT)SendMessageW(edit,WM_GETFONT,0,0)!=font) return error("WM_GETFONT");
        SendMessageW(edit,EM_SETMARGINS,EC_LEFTMARGIN|EC_RIGHTMARGIN,MAKELPARAM(0,0));
        RECT rect{pixels,pixels/2,width-pixels,height-pixels/2};
        SendMessageW(edit,EM_SETRECTNP,0,(LPARAM)&rect);
        WCHAR copy[1024]{};
        if (!SetWindowTextW(edit,text) || GetWindowTextW(edit,copy,1024)!=len || wcscmp(text,copy))
            return error("EDIT text round-trip");
        SendMessageW(edit,EM_SETSEL,0,0);
        SendMessageW(edit,EM_SCROLLCARET,0,0);
        int count=(int)SendMessageW(edit,EM_GETLINECOUNT,0,0);
        printf("EDIT %d lines font_handle=match text=match UTF16=%d\n",count,len);
        if (count!=lines) return error("unexpected wrapping");
        int tops[lines]{};
        for (int i=0;i<lines;++i) {
            int at=(int)SendMessageW(edit,EM_LINEINDEX,i,0);
            LRESULT pos=SendMessageW(edit,EM_POSFROMCHAR,at,0);
            if (at<0 || pos==-1 || wcsncmp(text+at,rows[i],wcslen(rows[i])))
                return error("EDIT line index or position");
            tops[i]=(short)HIWORD(pos);
        }
        y0=tops[0];step=tops[1]-y0;
        printf("EDIT first_y=%d line_step=%d pixels_per_em=%d\n",y0,step,pixels);
        if (y0<0 || step<=0 || tops[lines-1]+step>height) return error("EDIT viewport clipping");
        for (int i=0;i<lines;++i) if (tops[i]!=y0+i*step) return error("EDIT inconsistent line step");
        BITMAPINFO dib{};
        dib.bmiHeader.biSize=sizeof(BITMAPINFOHEADER);
        dib.bmiHeader.biWidth=width; dib.bmiHeader.biHeight=-height;
        dib.bmiHeader.biPlanes=1; dib.bmiHeader.biBitCount=32;
        bitmap=CreateDIBSection(dc,&dib,DIB_RGB_COLORS,(void**)&bits,nullptr,0);
        if (!bitmap || !bits || !SelectObject(dc,bitmap)) return error("CreateDIBSection");
        // Keep independent GDI measurements to compare against the EDIT raster.
        Bounds reference[lines];
        PatBlt(dc,0,0,width,height,WHITENESS);
        SetTextColor(dc,RGB(0,0,0)); SetBkColor(dc,RGB(255,255,255));
        for (int i=0;i<lines;++i)
            if (!TextOutW(dc,pixels,tops[i],rows[i],(int)wcslen(rows[i]))) return error("TextOutW");
        GdiFlush();
        for (int i=0;i<lines;++i) reference[i]=ink(tops[i],step);
        PatBlt(dc,0,0,width,height,WHITENESS);
        int saved=SaveDC(dc);
        SendMessageW(edit,WM_PRINTCLIENT,(WPARAM)dc,PRF_CLIENT|PRF_ERASEBKGND);
        RestoreDC(dc,saved);
        GdiFlush();
        if (!save(capture)) return false;
        bool ok=true;
        int gap=height, previous=-1;
        for (int i=0;i<lines;++i) {
            Bounds box=ink(tops[i],step), ref=reference[i];
            int dx=box.ink && ref.ink ? (box.right-box.left)-(ref.right-ref.left) : 0;
            printf("row=%d gdi_advance=%ld gdi_ink=%d edit_ink=%d width_delta=%d box=%d,%d..%d,%d\n",
                   i+1,ext[i].cx,ref.ink,box.ink,dx,box.left,box.top,box.right,box.bottom);
            // GDI can cache a previous file's layout for a same-named face.
            // Repeated lines still match in that case, even for garbled text.
            if (!box.ink || !ref.ink || box.left<=0 || box.right>=width-1 || abs(dx)>2) ok=false;
            if (box.ink && i && previous>=0) {
                int distance=tops[i]+box.top-previous-1;
                if (distance<gap) gap=distance;
            }
            if (box.ink) previous=tops[i]+box.bottom;
        }
        // Verify two identical lines have identical ink masks at the native
        // baseline interval. No custom line height or line padding is applied.
        int changed=0;
        for (int j=0;j<step*width;++j)
            changed+=((bits[y0*width+j]^bits[(y0+step)*width+j])&0xffffff)!=0;
        printf("repeated_line_pixel_delta=%d minimum_blank_rows=%d\n",changed,gap);
        if (!ok || changed || gap<1) return error("blank or clipped EDIT rows, width mismatch, repeated-line mismatch, or no gap");
        return true;
    }
};

static void check(const WCHAR *path) {
    WCHAR dest[1024];
    ++cases;
    printf("\ncase=%d file=%s\n",cases,Utf8(path).text);
    if (swprintf(dest,1024,L"%ls\\DESK%04d.BMP",outdir,cases)<0) { error("output path"); ++failures; return; }
    Test test;
    if (test.run(path,dest)) puts("PASS");
    else ++failures;
}

static bool manifest(const WCHAR *path) {
    FILE *f=_wfopen(path,L"rb");
    if (!f) return error("manifest");
    char line[4096]; WCHAR wide[1024];
    while (fgets(line,sizeof(line),f)) {
        line[strcspn(line,"\r\n")]=0;
        const char *s=line;
        if (!strncmp(s,"\xef\xbb\xbf",3)) s+=3;
        if (!*s || *s=='#') continue;
        if (!MultiByteToWideChar(CP_UTF8,MB_ERR_INVALID_CHARS,s,-1,wide,1024)) {
            fclose(f); return error("manifest path");
        }
        check(wide);
    }
    bool ok=!ferror(f);
    fclose(f);
    return ok;
}

int wmain(int argc,WCHAR **argv) {
    setvbuf(stdout,nullptr,_IONBF,0);
    int i=1;
    for (;i+1<argc;i+=2) {
        if (!wcscmp(argv[i],L"--out")) outdir=argv[i+1];
        else if (!wcscmp(argv[i],L"--pixels")) pixels=_wtoi(argv[i+1]);
        else break;
    }
    if (i>=argc || pixels<16 || pixels>96) {
        puts("desktop.exe [--out directory] [--pixels 16..96] file.ttf ... | @files.txt");
        return 2;
    }
    if (!CreateDirectoryW(outdir,nullptr) && GetLastError()!=ERROR_ALREADY_EXISTS) {
        error("create output directory");return 2;
    }
    WNDCLASSW cls{};
    cls.lpfnWndProc=hostProc;cls.hInstance=GetModuleHandleW(nullptr);cls.lpszClassName=L"SoraProofHost";
    if (!RegisterClassW(&cls)) { error("register desktop window class");return 2; }
    for (;i<argc;++i) {
        if (*argv[i]==L'@') { if (!manifest(argv[i]+1)) ++failures; }
        else check(argv[i]);
    }
    printf("\nDesktop EDIT cases=%d failures=%d\n",cases,failures);
    return cases && !failures ? 0 : 1;
}
