// Classic Notepad integration probe for a disposable Windows desktop.
// zig c++ -target aarch64-windows-gnu -municode -std=c++17 -O2 -fno-exceptions
//   -fno-rtti -nostdlib++ notepad.cpp -lgdi32 -luser32 -o notepadproof.exe
// notepadproof.exe --out C:\Notepad @fonts.txt > C:\notepad.log 2>&1
// Input format and proof samples mirror desktop.cpp. Use UTF-8 paths, one per
// line, relative to the working directory. Session-font registration is required
// across process boundaries. No registry font installation or file copying.
// Only the new process created for each test is ever addressed or closed.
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
    L"ဉကု ဉစု ဉပု ဉစုံ ဉမှ ဉမျှ ဉမြန် ခေါ်” ပေါ်%",
    L"Sora  ၀၁၂၃၄၅၆၇၈၉  0123456789"
};
static constexpr int lines = sizeof(rows)/sizeof(*rows);
static const WCHAR *outdir = L".";
static int pixels = 20, cases = 0, failures = 0;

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


static WCHAR app[MAX_PATH]{};
static bool forceDialog=false;

static bool owns(HWND w,DWORD pid) {
    DWORD actual=0;
    return w && GetWindowThreadProcessId(w,&actual) && actual==pid;
}

struct Probe {
    File file;
    WCHAR path[1024]{};
    bool registered=false;
    PROCESS_INFORMATION proc{};
    HWND host=nullptr,edit=nullptr,dialog=nullptr;
    HDC dc=nullptr;
    HFONT font=nullptr;
    HBITMAP bitmap=nullptr;
    DWORD *bits=nullptr;
    int width=0,height=0,step=0,y0=0;
    bool rich=false, viaDialog=false;

    LRESULT send(HWND w, UINT msg, WPARAM wp=0, LPARAM lp=0) const {
        DWORD_PTR result=0;
        // VM scheduling pauses can exceed the usual hung-window threshold.
        // Wait for the specific process, with a bounded timeout on every call.
        if (!owns(w,proc.dwProcessId) || !SendMessageTimeoutW(w,msg,wp,lp,
            SMTO_ERRORONEXIT|SMTO_BLOCK,30000,&result)) return -1;
        return (LRESULT)result;
    }

    // These queries are read-only. Under load the editor may still be
    // repainting after EM_SCROLLCARET. Never repeat a write on a timeout.
    LRESULT position(UINT message, int index) const {
        for (int attempt=0;attempt<3;++attempt) {
            SetLastError(ERROR_SUCCESS);
            LRESULT result=send(edit,message,index);
            if (result!=-1 || GetLastError()!=ERROR_TIMEOUT) return result;
            printf("editor position timeout message=%u index=%d attempt=%d\n",
                   message,index,attempt+1);
            Sleep(100);
        }
        return -1;
    }

    bool close() {
        bool ok=true;
        if (proc.hProcess) {
            if (owns(dialog,proc.dwProcessId)) PostMessageW(dialog,WM_COMMAND,IDCANCEL,0);
            if (owns(edit,proc.dwProcessId)) send(edit,EM_SETMODIFY,FALSE,0);
            if (owns(host,proc.dwProcessId)) PostMessageW(host,WM_CLOSE,0,0);
            if (WaitForSingleObject(proc.hProcess,15000)!=WAIT_OBJECT_0) {
                // Only our own process handle. No PID search or external windows.
                printf("Closing unresponsive test process %lu\n",proc.dwProcessId);
                // WM_CLOSE can finish between the timeout and TerminateProcess.
                // The signaled process handle confirms exit in either case.
                TerminateProcess(proc.hProcess,1);
                if (WaitForSingleObject(proc.hProcess,15000)!=WAIT_OBJECT_0)
                    ok=error("Notepad cleanup");
            }
            CloseHandle(proc.hThread);
            CloseHandle(proc.hProcess);
        }
        if (dc) DeleteDC(dc);
        if (bitmap) DeleteObject(bitmap);
        if (font) DeleteObject(font);
        if (registered) {
            if (!RemoveFontResourceExW(path,0,nullptr)) ok=error("RemoveFontResourceExW");
            else printf("temporary session font removed\n");
        }
        return ok;
    }

    static BOOL CALLBACK child(HWND w,LPARAM data) {
        Probe &p=*(Probe*)data;
        if (!owns(w,p.proc.dwProcessId) || !IsWindowVisible(w)) return TRUE;
        WCHAR name[128]{};
        GetClassNameW(w,name,128);
        bool rich=!_wcsnicmp(name,L"RichEdit",8);
        if (!rich && _wcsicmp(name,L"Edit")) return TRUE;
        if (!(GetWindowLongPtrW(w,GWL_STYLE)&ES_MULTILINE)) return TRUE;
        p.edit=w; p.rich=rich;
        printf("child=%p class=%s multiline=1\n",(void*)w,Utf8(name).text);
        return FALSE;
    }

    static BOOL CALLBACK top(HWND w,LPARAM data) {
        Probe &p=*(Probe*)data;
        if (!owns(w,p.proc.dwProcessId) || !IsWindowVisible(w)) return TRUE;
        WCHAR name[128]{};
        GetClassNameW(w,name,128);
        if (!wcscmp(name,L"#32770") && GetDlgItem(w,0x470) && GetDlgItem(w,0x472))
            p.dialog=w;
        if (!_wcsicmp(name,L"Notepad") && !p.edit) {
            EnumChildWindows(w,child,data);
            if (p.edit) p.host=w;
        }
        return TRUE;
    }

    bool launch() {
        STARTUPINFOW si{}; si.cb=sizeof(si);
        si.dwFlags=STARTF_USESHOWWINDOW;si.wShowWindow=SW_SHOWNORMAL;
        if (!CreateProcessW(app,nullptr,nullptr,nullptr,FALSE,0,nullptr,nullptr,&si,&proc))
            return error("CreateProcessW classic Notepad");
        printf("process=%lu app=%s\n",proc.dwProcessId,Utf8(app).text);
        // Cold startup in a VM can take longer than the control's normal
        // message timeout. Never treat a timed-out query as an empty file.
        WaitForInputIdle(proc.hProcess,30000);
        for (int i=0;i<120 && !edit;++i) {
            if (WaitForSingleObject(proc.hProcess,0)!=WAIT_TIMEOUT) {
                DWORD code=0;
                if (GetExitCodeProcess(proc.hProcess,&code))
                    printf("Notepad exit code 0x%08lx\n",code);
                return error("new Notepad exited or redirected to another process");
            }
            EnumWindows(top,(LPARAM)this);
            if (!edit) Sleep(50);
        }
        if (!host || !edit || !IsChild(host,edit) || !owns(edit,proc.dwProcessId))
            return error("no classic Notepad editor in new process");
        LRESULT length=send(edit,WM_GETTEXTLENGTH);
        if (length<0) return error("cannot verify empty editor at startup");
        if (length!=0) return error("refusing to overwrite nonempty document");
        printf("host=%p class=Notepad verified child PID=%lu\n",(void*)host,proc.dwProcessId);
        ShowWindow(host,SW_RESTORE);
        if (!SetWindowPos(host,HWND_TOP,0,0,width+64,height+132,SWP_SHOWWINDOW))
            return error("size Notepad");
        return true;
    }

    // Some Windows builds restrict cross-process GDI handles. In that case use
    // the classic English Format > Font common dialog to create an app-owned
    // HFONT. No remote memory operations or private window messages are used.
    static UINT fontCommand(HMENU menu) {
        for (int i=0;i<GetMenuItemCount(menu);++i) {
            HMENU sub=GetSubMenu(menu,i);
            if (sub) {
                UINT id=fontCommand(sub);
                if (id) return id;
            } else {
                WCHAR caption[128]{};
                GetMenuStringW(menu,i,caption,128,MF_BYPOSITION);
                WCHAR clean[128]{}; int n=0;
                for (int j=0;caption[j] && caption[j]!='\t';++j)
                    if (caption[j]!='&') clean[n++]=caption[j];
                if (!_wcsnicmp(clean,L"Font",4)) return GetMenuItemID(menu,i);
            }
        }
        return 0;
    }
    bool combo(int id,const WCHAR *item) {
        HWND box=GetDlgItem(dialog,id);
        LRESULT index=send(box,CB_FINDSTRINGEXACT,(WPARAM)-1,(LPARAM)item);
        if (index<0 || send(box,CB_SETCURSEL,index)<0) {
            printf("missing font dialog field %d value=%s\n",id,Utf8(item).text);
            return false;
        }
        send(dialog,WM_COMMAND,MAKEWPARAM(id,CBN_SELCHANGE),(LPARAM)box);
        return true;
    }
    bool chooseFont() {
        UINT cmd=fontCommand(GetMenu(host));
        if (!cmd || !PostMessageW(host,WM_COMMAND,cmd,0)) return error("Format > Font command");
        for (int i=0;i<80 && !dialog;++i) { Sleep(50);EnumWindows(top,(LPARAM)this); }
        if (!dialog) return error("Notepad font dialog");
        printf("Notepad font dialog handle=%p\n",(void*)dialog);
        const WCHAR *style=file.italic?(file.weight==700?L"Bold Italic":L"Italic"):
                                       (file.weight==700?L"Bold":L"Regular");
        if (!combo(0x470,file.family) || !combo(0x471,style)) return error("font dialog selection");
        WCHAR points[16]{};
        swprintf(points,16,L"%d",MulDiv(pixels,72,GetDeviceCaps(dc,LOGPIXELSY)));
        HWND size=GetDlgItem(dialog,0x472);
        if (send(size,WM_SETTEXT,0,(LPARAM)points)!=TRUE) return error("font dialog size");
        send(dialog,WM_COMMAND,MAKEWPARAM(0x472,CBN_EDITCHANGE),(LPARAM)size);
        PostMessageW(dialog,WM_COMMAND,MAKEWPARAM(IDOK,BN_CLICKED),(LPARAM)GetDlgItem(dialog,IDOK));
        for (int i=0;i<80 && IsWindow(dialog);++i) Sleep(50);
        if (IsWindow(dialog)) return error("font dialog confirmation");
        dialog=nullptr;viaDialog=true;
        return true;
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
    bool run(const WCHAR *input,const WCHAR *capture) {
        DWORD n=GetFullPathNameW(input,1024,path,nullptr);
        if (!n || n>=1024 || !file.load(path)) return false;
        int faces=AddFontResourceExW(path,0,nullptr);
        if (faces<=0) return error("AddFontResourceExW session font");
        registered=true;
        printf("temporary session font faces=%d\n",faces);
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
        if (!launch()) return false;
        bool direct=false;
        if (!forceDialog) {
            LRESULT old=send(edit,WM_GETFONT);
            send(edit,WM_SETFONT,(WPARAM)font,TRUE);
            LRESULT used=send(edit,WM_GETFONT);
            printf("WM_GETFONT before=%p requested=%p returned=%p\n",(void*)old,(void*)font,(void*)used);
            direct=used==(LRESULT)font;
            if (direct) {
                // A foreign handle may round-trip even if the renderer cannot
                // select it. Check the native step before trusting the result.
                send(edit,WM_SETTEXT,0,(LPARAM)L"X\r\nX");
                LRESULT p0=send(edit,EM_POSFROMCHAR,0);
                LRESULT p1=send(edit,EM_POSFROMCHAR,send(edit,EM_LINEINDEX,1));
                int native=(short)HIWORD(p1)-(short)HIWORD(p0);
                printf("WM_SETFONT trial line step=%d expected=%ld\n",native,tm.tmHeight);
                direct=native>0 && abs(native-tm.tmHeight)<=2;
                send(edit,WM_SETTEXT,0,(LPARAM)L"");
                if (!direct) send(edit,WM_SETFONT,old,TRUE);
            }
        }
        if (!direct && !chooseFont()) return false;
        HFONT reported=(HFONT)send(edit,WM_GETFONT);
        LOGFONTW lf{};
        if (GetObjectW(reported,sizeof(lf),&lf)==sizeof(lf)) {
            printf("editor font=%s weight=%ld italic=%d height=%ld\n",
                   Utf8(lf.lfFaceName).text,lf.lfWeight,!!lf.lfItalic,lf.lfHeight);
            if (_wcsicmp(file.family,lf.lfFaceName) || !!lf.lfItalic!=file.italic ||
                lf.lfWeight!=file.weight) return error("editor font mismatch");
        } else return error("cannot verify control font");
        printf("font selection=%s\n",viaDialog?"Notepad font dialog":"WM_SETFONT");
        RECT view{};
        if (!GetClientRect(edit,&view)) return error("editor client rectangle");
        printf("editor client=%ldx%ld requested=%dx%d\n",view.right,view.bottom,width,height);
        width=(view.right+3)&~3;height=view.bottom;
        if (width<=0 || width>8192 || height<=0 || height>4096) return error("client size");
        send(edit,EM_SETMARGINS,EC_LEFTMARGIN|EC_RIGHTMARGIN,MAKELPARAM(pixels/2,pixels/2));
        WCHAR copy[1024]{};
        if (send(edit,WM_SETTEXT,0,(LPARAM)text)!=TRUE ||
            send(edit,WM_GETTEXT,1024,(LPARAM)copy)!=len || wcscmp(text,copy))
            return error("Notepad text round-trip");
        send(edit,EM_SETSEL,0,0);
        send(edit,EM_SCROLLCARET);
        int count=(int)send(edit,EM_GETLINECOUNT);
        printf("editor lines=%d text=match UTF16=%d\n",count,len);
        if (count!=lines) return error("unexpected wrapping");
        int tops[lines]{}, caretX=0;
        for (int i=0;i<lines;++i) {
            int at=(int)position(EM_LINEINDEX,i);
            size_t chars=wcslen(rows[i]);
            if (at<0 || at>=len || chars>size_t(len-at) ||
                (!rich && wcsncmp(text+at,rows[i],chars)))
                return error("editor line index");
            LRESULT pos=position(EM_POSFROMCHAR,at);
            if (pos==-1) return error("editor line position");
            tops[i]=(short)HIWORD(pos);
            if (!i) caretX=(short)LOWORD(pos);
        }
        y0=tops[0];step=tops[1]-y0;
        printf("editor first_y=%d line_step=%d pixels_per_em=%d\n",y0,step,pixels);
        if (y0<0 || step<=0 || tops[lines-1]+step>height) return error("editor viewport clipping");
        for (int i=0;i<lines;++i) if (tops[i]!=y0+i*step) return error("inconsistent line step");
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
        // Capture only the blank document we populated in our own guest process.
        if (!owns(edit,proc.dwProcessId) || !IsChild(host,edit)) return error("editor closed");
        int saved=SaveDC(dc);
        BOOL printed=PrintWindow(edit,dc,PW_CLIENTONLY);
        RestoreDC(dc,saved);
        GdiFlush();
        if (!printed || !ink(y0,step).ink) {
            // Window printing can be unavailable without desktop composition.
            // Ask the edit control itself to repaint into the bitmap.
            PatBlt(dc,0,0,width,height,WHITENESS);
            saved=SaveDC(dc);
            send(edit,WM_PRINTCLIENT,(WPARAM)dc,PRF_CLIENT|PRF_ERASEBKGND);
            RestoreDC(dc,saved);
            GdiFlush();
            printed=ink(y0,step).ink>0;
            if (printed) puts("Captured editor via WM_PRINTCLIENT");
        }
        if (!printed) {
            if (!owns(edit,proc.dwProcessId) || !IsChild(host,edit) ||
                !IsWindowVisible(edit)) return error("editor not visible");
            RedrawWindow(edit,nullptr,nullptr,RDW_INVALIDATE|RDW_ERASE|RDW_UPDATENOW);
            HDC client=GetDC(edit);
            if (!client) return error("editor device context");
            printed=BitBlt(dc,0,0,view.right,view.bottom,client,0,0,SRCCOPY);
            ReleaseDC(edit,client);
            GdiFlush();
            if (printed) puts("Captured visible editor client");
        }
        if (!save(capture)) return false;
        if (!printed) return error("capture editor client");
        // The first two lines are identical. A visible insertion caret
        // inverts a full vertical strip at the first character. Accept
        // only that exact difference, keeping the saved capture untouched.
        Bounds changed;
        for (int y=0;y<step;++y) for (int x=0;x<width;++x) {
            int j=(y0+y)*width+x;
            DWORD delta=(bits[j]^bits[j+step*width])&0xffffff;
            if (!delta) continue;
            if (delta!=0xffffff || x<caretX || x>caretX+2)
                return error("repeated-line pixels differ outside the caret");
            changed.add(x,y);
        }
        if (changed.ink) {
            if (changed.left!=caretX || changed.ink!=step*(changed.right-caretX+1))
                return error("incomplete insertion caret");
            for (int y=0;y<step;++y) for (int x=caretX;x<=changed.right;++x)
                bits[(y0+y)*width+x]^=0xffffff;
        }
        printf("caret_pixels=%d caret_x=%d\n",changed.ink,caretX);
        bool ok=abs(step-tm.tmHeight)<=3;
        if (!ok) printf("native line step differs from reference\n");
        int gap=height, previous=-1;
        for (int i=0;i<lines;++i) {
            Bounds box=ink(tops[i],step), ref=reference[i];
            int dx=box.ink && ref.ink ? (box.right-box.left)-(ref.right-ref.left) : 0;
            printf("row=%d gdi_advance=%ld gdi_ink=%d edit_ink=%d width_delta=%d box=%d,%d..%d,%d\n",
                   i+1,ext[i].cx,ref.ink,box.ink,dx,box.left,box.top,box.right,box.bottom);
            if (!box.ink || !ref.ink || box.left<=0 || box.right>=view.right-1 ||
                abs(dx)>2) ok=false;
            if (box.ink && i && previous>=0) {
                int distance=tops[i]+box.top-previous-1;
                if (distance<gap) gap=distance;
            }
            if (box.ink) previous=tops[i]+box.bottom;
        }
        // Verify two identical lines have identical ink masks at the native
        // baseline interval. No custom line height or line padding is applied.
        int differences=0;
        for (int j=0;j<step*width;++j)
            differences+=((bits[y0*width+j]^bits[(y0+step)*width+j])&0xffffff)!=0;
        printf("repeated_line_pixel_delta=%d minimum_blank_rows=%d\n",differences,gap);
        if (!ok || differences || gap<1) return error("blank or clipped EDIT rows, repeated-line mismatch, or no gap");
        return true;
    }
};

static void check(const WCHAR *path) {
    WCHAR dest[1024];
    ++cases;
    printf("\ncase=%d file=%s\n",cases,Utf8(path).text);
    if (swprintf(dest,1024,L"%ls\\NOTE%04d.BMP",outdir,cases)<0) { error("output path"); ++failures; return; }
    Probe test;
    bool ok=test.run(path,dest);
    bool clean=test.close();
    if (ok && clean) puts("PASS");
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
        if (!wcscmp(argv[i],L"--dialog")) { forceDialog=true; --i; continue; }
        if (!wcscmp(argv[i],L"--app")) {
            DWORD n=GetFullPathNameW(argv[i+1],MAX_PATH,app,nullptr);
            if (!n || n>=MAX_PATH) return 2;
            continue;
        }
        if (!wcscmp(argv[i],L"--out")) outdir=argv[i+1];
        else if (!wcscmp(argv[i],L"--pixels")) pixels=_wtoi(argv[i+1]);
        else break;
    }
    if (i>=argc || pixels<16 || pixels>96) {
        puts("notepadproof.exe [--app Notepad.exe] [--dialog] [--out directory] [--pixels 16..96] file.ttf ... | @files.txt");
        return 2;
    }
    if (!CreateDirectoryW(outdir,nullptr) && GetLastError()!=ERROR_ALREADY_EXISTS) {
        error("create output directory");return 2;
    }
    if (!app[0]) {
        UINT len=GetSystemDirectoryW(app,MAX_PATH);
        if (!len || len+16>=MAX_PATH) return 2;
        wcscat(app,L"\\notepad.exe");
        if (GetFileAttributesW(app)==INVALID_FILE_ATTRIBUTES) {
            len=GetWindowsDirectoryW(app,MAX_PATH);
            if (!len || len+16>=MAX_PATH) return 2;
            wcscat(app,L"\\notepad.exe");
        }
    }
    const WCHAR *last=wcsrchr(app,L'\\');
    if (!last || _wcsicmp(last+1,L"notepad.exe") || GetFileAttributesW(app)==INVALID_FILE_ATTRIBUTES) {
        printf("Expected classic Notepad.exe, got %s\n",Utf8(app).text);return 2;
    }
    for (;i<argc;++i) {
        if (*argv[i]==L'@') { if (!manifest(argv[i]+1)) ++failures; }
        else check(argv[i]);
    }
    printf("\nNotepad cases=%d failures=%d\n",cases,failures);
    return cases && !failures ? 0 : 1;
}
