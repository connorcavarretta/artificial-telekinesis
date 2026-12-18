"""Interactive HERO replay. Open the window, choose a subject and port, then start."""
import queue
import threading
import tkinter as tk
from tkinter import ttk

import numpy as np
from serial.tools import list_ports

from hero_stream import BLOCK, FS, PREFIX, prepare, stream, subjects

BG, PANEL, INK, MUTED = "#0b1826", "#11273a", "#f1f7ff", "#a9bed1"
TEAL, GOLD = "#52dfc5", "#ffca77"
PREVIEW = "Desktop preview"


def eyes(canvas, cx, cy, closed):
    for offset in (-51, 51):
        x = cx+offset
        canvas.create_line(x-36, cy-28, x, cy-45, x+36, cy-30, smooth=True,
                           width=4, fill=MUTED, capstyle="round")
        if closed:
            canvas.create_line(x-37, cy, x, cy+31, x+37, cy, smooth=True,
                               width=5, fill=INK, capstyle="round")
            for d in (-20, 0, 20):
                y = cy+15-abs(d)*.2
                canvas.create_line(x+d,y,x+1.2*d,y+8,width=2,fill=INK)
        else:
            canvas.create_polygon(x-40,cy,x-20,cy-23,x+20,cy-23,x+40,cy,
                                  x+20,cy+23,x-20,cy+23,smooth=True,fill=INK)
            for r, color in ((17, "#117c7a"), (10, BG)):
                canvas.create_oval(x-r,cy-r,x+r,cy+r,fill=color,outline="")
            canvas.create_oval(x-8,cy-9,x-1,cy-2,fill="white",outline="")


class Monitor:
    def __init__(self, root):
        self.root = root
        root.title("EXP-008  /  HERO EEG replay")
        root.geometry("1080x660")
        root.minsize(900,590)
        root.configure(bg=BG)
        self.events = queue.Queue()
        self.cancel = threading.Event()
        self.busy = False
        self.data = None
        self.note = tk.StringVar(value="Choose a USB port for the board or use desktop preview.")
        bar = tk.Frame(root,bg=BG)
        bar.pack(fill="x",padx=22,pady=16)
        tk.Label(bar,text="EEG replay",bg=BG,fg=INK,font=("Segoe UI",17,"bold")).pack(side="left",padx=(0,20))
        for label, attr, width in [("Subject","subject",9), ("Connection","port",20)]:
            tk.Label(bar,text=label,bg=BG,fg=MUTED).pack(side="left",padx=6)
            box = ttk.Combobox(bar,width=width,state="readonly")
            box.pack(side="left")
            setattr(self,attr,box)
        available = subjects()
        self.subject.configure(values=available)
        if available:
            self.subject.current(0)
        self.refresh()
        self.buttons = []
        for name, action in [("Refresh",self.refresh),("Start",self.start),("Stop",self.cancel.set)]:
            button = ttk.Button(bar,text=name,command=action,width=8)
            button.pack(side="left",padx=(8,0))
            self.buttons.append(button)
        self.buttons[-1].configure(state="disabled")
        self.canvas = tk.Canvas(root,bg=BG,highlightthickness=0)
        self.canvas.pack(fill="both",expand=True,padx=22)
        tk.Label(root,textvariable=self.note,bg=BG,fg=MUTED,anchor="w",
                 font=("Segoe UI",10),wraplength=850).pack(fill="x",padx=24,pady=12)
        root.protocol("WM_DELETE_WINDOW",self.close)
        self.closing = False
        self.canvas.bind("<Configure>",lambda e:self.draw())
        root.after(25,self.poll)

    def refresh(self):
        self.port.configure(values=[PREVIEW]+[p.device for p in list_ports.comports()])
        self.port.current(0)

    def close(self):
        self.closing = True
        self.cancel.set()

    def start(self):
        if not self.subject.get():
            self.note.set("No paired R01/R02 EDF files found in eegdata.")
            return
        self.busy = True
        self.cancel.clear()
        self.data = None
        self.n = 0
        self.threshold = 0
        self.source = self.port.get()
        self.note.set("Loading Oz recordings and connecting…")
        for w in [self.subject,self.port,*self.buttons[:2]]:
            w.configure(state="disabled")
        self.buttons[-1].configure(state="normal")
        self.draw()
        threading.Thread(target=self.worker,args=(self.subject.get(),self.source),daemon=True).start()

    def worker(self,subject,source):
        try:
            replay = prepare(subject)
            self.events.put(("data",replay))
            note = "Complete. Output off."
            for item in stream(replay, None if source==PREVIEW else source, cancel=self.cancel):
                self.events.put(("block",item))
                if item[3] == b"R":
                    note = "Calibration retry • insufficient separation. LED off. Select another subject or restart."
            if self.cancel.is_set():
                note = "Stopped. Output off."
        except Exception as exc:
            note = f"Replay error • {exc}"
        self.events.put(("end",note))

    def poll(self):
        changed = False
        while not self.events.empty():
            kind, obj = self.events.get()
            changed = True
            if kind == "data":
                self.data = obj
                self.uv = obj.uv
                self.scale = max(25, np.ceil(np.max(np.abs(self.uv))/25)*25)
                self.led = np.zeros(len(self.uv),bool)
            elif kind == "block":
                i, mask, self.threshold, _ = obj
                self.n = i+BLOCK
                self.led[i:self.n] = mask & (1 << np.arange(BLOCK))
                self.note.set("Eye graphic follows the recording label. The green strip shows the controller output.")
            else:
                self.busy = False
                self.note.set(obj)
                self.buttons[-1].configure(state="disabled")
                for w in self.buttons[:2]:
                    w.configure(state="normal")
                for w in (self.subject,self.port):
                    w.configure(state="readonly")
        if self.closing and not self.busy:
            self.root.destroy()
            return
        if changed:
            self.draw()
        self.root.after(25,self.poll)

    def draw(self):
        c = self.canvas
        c.delete("all")
        w,h = c.winfo_width(),c.winfo_height()
        if w < 400:
            return

        def text(x,y,s,size=11,color=MUTED,anchor="w"):
            c.create_text(x,y,text=s,anchor=anchor,fill=color,font=("Segoe UI",size,"bold" if size>=15 else "normal"))

        if self.data is None or not self.n:
            eyes(c,w/2,h/2-26,False)
            text(w/2,h/2+44,"Preparing replay…" if self.busy else "Ready for Oz replay",18,INK,"center")
            return
        d = self.data
        phase,closed = d.label(self.n-1)
        total = len(self.uv)
        right = w-245
        text(0,20,f"{d.subject}   /   {self.source}",17,INK)
        text(right-20,20,f"{self.n/FS:5.1f}  /  {total/FS:.1f} s",13,TEAL,"e")
        c.create_rectangle(0,49,right-12,h-105,fill=PANEL,outline="")
        c.create_rectangle(right,49,w,h-105,fill=PANEL,outline="")
        text(20,74,"OZ    /    SIMULATED ADC INPUT    •    µV    /    160 Hz")
        l,r,top,bottom = 65,right-32,107,h-165
        mid = (top+bottom)/2
        for f in (-1,-.5,0,.5,1):
            y = mid-f*(bottom-top)/2
            c.create_line(l,y,r,y,fill="#385267" if f==0 else "#203b50")
            text(l-9,y,f"{f*self.scale:g}",9,MUTED,"e")
        for i in range(6):
            x = l+(r-l)*i/5
            c.create_line(x,top,x,bottom,fill="#203b50")
            text(x,bottom+37,f"{i-5} s" if i<5 else "now",9,MUTED,"center")
        start = max(0,self.n-5*FS)
        x = r+(np.arange(start,self.n)-self.n+1)*(r-l)/(5*FS)
        y = mid-self.uv[start:self.n]*(bottom-top)/(2*self.scale)
        c.create_line(*np.column_stack([x,y]).ravel(),fill=TEAL,width=1.5)
        c.create_rectangle(l,bottom+10,r,bottom+19,fill="#30495d",outline="")
        edge = np.diff(np.r_[0,self.led[start:self.n],0])
        for a,b in zip(np.flatnonzero(edge>0),np.flatnonzero(edge<0)):
            c.create_rectangle(x[a],bottom+10,x[b-1]+1,bottom+19,fill="#91ea84",outline="")
        cx = (right+w)/2
        text(cx,78,"R02   /   LABEL" if closed else "R01   /   LABEL",11,MUTED,"center")
        eyes(c,cx,143,closed)
        text(cx,199,"Eyes closed" if closed else "Eyes open",18,INK,"center")
        on = self.busy and self.led[self.n-1]
        c.create_oval(cx-12,230,cx+12,254,fill="#91ea84" if on else "#385267",outline="")
        text(cx,276,("Preview" if self.source==PREVIEW else "HERO")+(" LED on" if on else " LED off"),15,INK,"center")
        text(cx,312,f"Threshold  {self.threshold:.1f} µV²" if self.threshold else "Calibrating…",11,GOLD,"center")
        text(0,h-79,f"{phase}   /   "+("closed" if closed else "open"),14,INK)
        text(w,h-79,"1 s settle + 5 s measure per state    •    then control",10,MUTED,"e")
        for a,b,color in [(0,PREFIX,GOLD),(PREFIX,2*PREFIX,GOLD),(2*PREFIX,d.open_end,"#78baff"),(d.open_end,total,TEAL)]:
            c.create_rectangle(a*w/total,h-54,b*w/total-2,h-39,fill=color,outline="")
        marker = w*self.n/total
        c.create_line(marker,h-60,marker,h-32,fill="white",width=4)
        for a,b,name in [(0,2*PREFIX,"Calibrate"),(2*PREFIX,d.open_end,"R01   •   Open"),(d.open_end,total,"R02   •   Closed")]:
            text((a+b)*w/(2*total),h-17,name,10,MUTED,"center")


if __name__ == "__main__":
    window = tk.Tk()
    Monitor(window)
    window.mainloop()
