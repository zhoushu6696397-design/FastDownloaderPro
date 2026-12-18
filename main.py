import os, re, math, threading, urllib.parse
from pathlib import Path
from tkinter import Tk, StringVar, ttk, filedialog, messagebox
import requests

APP = "极速下载器 Pro"
CHUNK = 1024 * 1024
PARTS = 8

def safe_name(s):
    s = urllib.parse.unquote(s or "download.bin")
    s = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "_", s).strip(" .")
    return s or "download.bin"

class Downloader:
    def __init__(self, url, folder, update):
        self.url, self.folder, self.update = url, Path(folder), update
        self.stop = threading.Event()
        self.pause = threading.Event()
        self.done = 0
        self.total = 0
        self.name = "获取文件信息中"
        self.error = None
        self.parts_dir = Path.home() / "极速下载器Pro" / str(abs(hash(url)))
        self.parts_dir.mkdir(parents=True, exist_ok=True)

    def run(self):
        try:
            self.folder.mkdir(parents=True, exist_ok=True)
            with requests.get(self.url, stream=True, timeout=(15,60)) as r:
                r.raise_for_status()
                self.total = int(r.headers.get("Content-Length", 0) or 0)
                cd = r.headers.get("Content-Disposition", "")
                m = re.search(r"filename\*=UTF-8''([^;]+)", cd, re.I)
                if m: self.name = safe_name(m.group(1))
                else:
                    m = re.search(r'filename="?([^";]+)', cd, re.I)
                    self.name = safe_name(m.group(1) if m else Path(urllib.parse.urlparse(r.url).path).name)
                ranges = r.headers.get("Accept-Ranges", "").lower() == "bytes"
            if self.total and ranges: self.parallel()
            else: self.single()
            if self.stop.is_set() or self.pause.is_set(): return
            target = self.folder / self.name
            tmp = target.with_suffix(target.suffix + ".download_tmp")
            with open(tmp, "wb") as out:
                for p in sorted(self.parts_dir.glob("*.part"), key=lambda x: (x.name != "single.part", x.name)):
                    with open(p, "rb") as f:
                        while True:
                            b = f.read(4*1024*1024)
                            if not b: break
                            out.write(b)
            if self.total and tmp.stat().st_size != self.total:
                tmp.unlink(missing_ok=True)
                raise RuntimeError("文件大小校验失败")
            os.replace(tmp, target)
            self.update("已完成", str(target))
        except Exception as e: self.update("失败", str(e))

    def parallel(self):
        n = min(PARTS, max(1, math.ceil(self.total/(2*8*1024*1024))))
        threads = []
        for i in range(n):
            a, b = i*self.total//n, (i+1)*self.total//n-1
            t = threading.Thread(target=self.worker, args=(a,b,i), daemon=True)
            threads.append(t); t.start()
        for t in threads: t.join()
        if self.error: raise RuntimeError(self.error)

    def worker(self, start, end, i):
        p = self.parts_dir / f"{i:02}.part"
        expected = end-start+1
        have = p.stat().st_size if p.exists() else 0
        if have > expected: p.unlink(); have = 0
        if have == expected:
            self.done += have
            return
        try:
            with requests.get(self.url, headers={"Range":f"bytes={start+have}-{end}"}, stream=True, timeout=(15,60)) as r:
                if r.status_code != 206: raise RuntimeError("服务器未正确支持 HTTP Range")
                with open(p, "ab") as f:
                    for block in r.iter_content(CHUNK):
                        if self.stop.is_set() or self.pause.is_set(): return
                        if block: f.write(block); self.done += len(block)
        except Exception as e: self.error = str(e)

    def single(self):
        p = self.parts_dir / "single.part"
        have = p.stat().st_size if p.exists() else 0
        headers = {"Range":f"bytes={have}-"} if have else {}
        with requests.get(self.url, headers=headers, stream=True, timeout=(15,60)) as r:
            if have and r.status_code != 206:
                p.unlink(missing_ok=True); have = 0; r.close()
                with requests.get(self.url, stream=True, timeout=(15,60)) as r2:
                    r2.raise_for_status()
                    self.total = int(r2.headers.get("Content-Length",0) or 0)
                    with open(p,"wb") as f:
                        for b in r2.iter_content(CHUNK):
                            if self.stop.is_set() or self.pause.is_set(): return
                            if b: f.write(b); self.done += len(b)
                return
            r.raise_for_status()
            if not self.total: self.total = int(r.headers.get("Content-Length",0) or 0)+have
            self.done = have
            with open(p,"ab" if have else "wb") as f:
                for b in r.iter_content(CHUNK):
                    if self.stop.is_set() or self.pause.is_set(): return
                    if b: f.write(b); self.done += len(b)

class App:
    def __init__(self, root):
        self.root=root; root.title(APP+" 1.0"); root.geometry("920x590"); root.minsize(760,480)
        self.url=StringVar(); self.folder=StringVar(value=str(Path.home()/"Downloads"))
        self.status=StringVar(value="就绪"); self.task=None; self.paused=False
        self._ui(); root.after(500,self.refresh)
    def _ui(self):
        f=ttk.Frame(self.root,padding=18); f.pack(fill="both",expand=True)
        ttk.Label(f,text=APP,font=("Microsoft YaHei UI",18,"bold")).pack(anchor="w")
        ttk.Label(f,text="HTTP / HTTPS 直链下载 · 多线程 · 暂停与续传",foreground="#667085").pack(anchor="w",pady=(2,16))
        g=ttk.LabelFrame(f,text="新建下载",padding=12); g.pack(fill="x")
        ttk.Label(g,text="下载链接").grid(row=0,column=0,sticky="w")
        ttk.Entry(g,textvariable=self.url).grid(row=0,column=1,sticky="ew",padx=8)
        ttk.Button(g,text="粘贴",command=self.paste).grid(row=0,column=2)
        ttk.Label(g,text="保存目录").grid(row=1,column=0,sticky="w",pady=10)
        ttk.Entry(g,textvariable=self.folder).grid(row=1,column=1,sticky="ew",padx=8,pady=10)
        ttk.Button(g,text="选择目录",command=self.choose).grid(row=1,column=2)
        g.columnconfigure(1,weight=1)
        bar=ttk.Frame(f); bar.pack(fill="x",pady=12)
        ttk.Button(bar,text="开始下载",command=self.start).pack(side="left",padx=(0,6))
        ttk.Button(bar,text="暂停",command=self.pause).pack(side="left",padx=6)
        ttk.Button(bar,text="继续",command=self.resume).pack(side="left",padx=6)
        ttk.Button(bar,text="停止",command=self.stop).pack(side="left",padx=6)
        ttk.Button(bar,text="打开下载目录",command=self.open_folder).pack(side="right")
        self.name=StringVar(value="尚未开始"); self.progress=ttk.Progressbar(f,maximum=100)
        ttk.Label(f,textvariable=self.name).pack(anchor="w",pady=(14,5)); self.progress.pack(fill="x")
        self.detail=StringVar(value="0%"); ttk.Label(f,textvariable=self.detail).pack(anchor="w",pady=6)
        ttk.Separator(f).pack(fill="x",pady=12)
        ttk.Label(f,textvariable=self.status).pack(anchor="w")
        ttk.Label(f,text="说明：实际速度受服务器、网络及账号权限限制；本程序不绕过网盘权限或会员限速。",foreground="#667085",wraplength=850).pack(anchor="w",pady=12)
    def paste(self):
        try: self.url.set(self.root.clipboard_get())
        except: pass
    def choose(self):
        p=filedialog.askdirectory(initialdir=self.folder.get())
        if p: self.folder.set(p)
    def start(self):
        u=self.url.get().strip()
        if not u.startswith(("http://","https://")):
            messagebox.showwarning("链接无效","请输入完整的 HTTP 或 HTTPS 文件直链。"); return
        self.task=Downloader(u,self.folder.get(),self.report); self.paused=False
        self.url.set(""); self.name.set("正在获取文件信息"); self.status.set("下载任务已启动")
        threading.Thread(target=self.task.run,daemon=True).start()
    def report(self,s,d=""):
        self.root.after(0,lambda:self.status.set(s+("："+d if d else "")))
        if s=="已完成": self.root.after(0,lambda:self.name.set(Path(d).name))
    def pause(self):
        if self.task: self.task.pause.set(); self.paused=True; self.status.set("已请求暂停；已下载部分保留")
    def resume(self):
        if self.task and self.paused:
            old=self.task; self.task=Downloader(old.url,str(old.folder),self.report); self.paused=False
            threading.Thread(target=self.task.run,daemon=True).start(); self.status.set("正在继续下载")
    def stop(self):
        if self.task: self.task.stop.set(); self.status.set("已请求停止")
    def refresh(self):
        t=self.task
        if t:
            if t.total:
                pct=min(100,t.done/t.total*100); self.progress["value"]=pct
                self.detail.set(f"{pct:.1f}%  ·  {t.done/1048576:.1f} MB / {t.total/1048576:.1f} MB")
            self.name.set(t.name)
        self.root.after(500,self.refresh)
    def open_folder(self):
        p=self.folder.get(); os.makedirs(p,exist_ok=True); os.startfile(p)

if __name__=="__main__":
    root=Tk(); App(root); root.mainloop()
