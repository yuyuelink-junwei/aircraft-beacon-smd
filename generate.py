#!/usr/bin/env python3
"""Aircraft beacon V2: red 1x/sec, white double-flash, never simultaneous.
NE555 clock ~9.86Hz -> CD4017 decade counter, 10 steps = ~1.01s cycle.
 Q0+Q1 -> red (0.20s), Q5 -> white, Q7 -> white (double flash).
80x50mm 2-layer, bottom GND pour, 5-12V in. Gerber zip, BOM,
schematic+timing chart, PCB preview, 3D-style render.
Coords mm, origin bottom-left.
"""
import os, zipfile, csv, math
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

BASE=os.path.dirname(os.path.abspath(__file__)); GBR=os.path.join(BASE,"gerber")
os.makedirs(GBR,exist_ok=True)
W,H=80.0,50.0

th=[]  # all-SMD version: no through-hole components
# vias: x,y,net
vias=[(15,12,"GND"),(24,5.5,"GND"),(33,14.5,"GND"),(34,13.5,"GND"),
      (38,27.04,"RED_B"),(54,44,"VCC"),(54,27.675,"GND"),(54,25.135,"GND"),
      (17,26.5,"GND"),(23,35.05,"GND"),(61,26.5,"GND"),(67,35.05,"GND"),
      (17.8,20.095,"VCC"),(28.5,23.905,"VCC"),(17.8,22.635,"TIMING"),
      (27.6,21.365,"TIMING"),(16.5,21.365,"CLK"),(43,18,"GND"),(6.8,5.5,"GND")]
mount=[(3.5,3.5),(76.5,3.5),(3.5,46.5),(76.5,46.5)]

def hpad(cx,cy,pw,ph,dx,nl,nr): return [(cx-dx,cy,pw,ph,nl),(cx+dx,cy,pw,ph,nr)]
def vpad(cx,cy,pw,ph,dy,nt,nb): return [(cx,cy+dy,pw,ph,nt),(cx,cy-dy,pw,ph,nb)]
smd=[]
# J1 JST PH SMD 2P centre (8,8.7): pin1 VIN north, pin2 GND south, tabs GND
smd+=[(6.8,9.7,1.6,1.0,"VIN"),(6.8,7.7,1.6,1.0,"GND"),
      (5.0,8.7,1.0,2.0,"GND"),(8.6,8.7,1.0,2.0,"GND")]
smd+=hpad(12.5,10,2.4,2.6,2.0,"VIN","VCC")          # D1 SS14
smd+=hpad(18,12,1.4,1.6,1.1,"GND","VCC")            # C1 10uF
smd+=vpad(24,7.5,1.2,1.0,0.95,"VCC","GND")          # C2 100nF
# U1 NE555 SOIC-8 centre (22,22), pin1 NW
u1w=[("GND",23.905),("TIMING",22.635),("CLK",21.365),("VCC",20.095)]
u1e=[("CTRL",20.095),("TIMING",21.365),("DISCH",22.635),("VCC",23.905)]
smd+=[(19.3,y,1.7,0.65,n) for n,y in u1w]+[(24.7,y,1.7,0.65,n) for n,y in u1e]
# U2 CD4017 SOIC-16 centre (48,24.5), pin1 NW
u2y=[28.945,27.675,26.405,25.135,23.865,22.595,21.325,20.055]
u2w=["Q5","Q1","Q0","Q2","Q6","Q7","Q3","GND"]
u2e=["VCC","GND","CLK","GND","NC","NC","NC","NC"]
smd+=[(45.3,y,1.7,0.65,n) for n,y in zip(u2w,u2y)]
smd+=[(50.7,y,1.7,0.65,n) for n,y in zip(u2e,u2y)]
smd+=vpad(29.5,24,1.2,1.0,0.95,"VCC","DISCH")       # R1 Ra 10k
smd+=vpad(29.5,20,1.2,1.0,0.95,"DISCH","TIMING")    # R2 Rb 68k
smd+=hpad(31,17,1.4,1.6,1.1,"TIMING","GND")         # C3 1uF timing
smd+=hpad(31,13.5,1.0,1.2,0.95,"CTRL","GND")        # C4 10nF
# OR diodes SOD-123: anode east (toward U2), cathode west
for cy,net in [(28.945,"WHITE_B"),(27.675,"RED_B"),(26.405,"RED_B"),(22.595,"WHITE_B")]:
    smd+=[(42.5,cy,1.2,1.0,net+"_A"),(40.5,cy,1.2,1.0,net)]
smd+=hpad(20,43,1.4,1.6,1.1,"VCC","RED_K")          # LED1 red 1206 anode west
smd+=hpad(60,43,1.4,1.6,1.1,"VCC","WHITE_K")        # LED2 white 1206 anode west
smd+=vpad(21.1,39.5,1.6,1.4,1.1,"RED_K","RED_C")    # R5 560R
smd+=vpad(61.1,39.5,1.6,1.4,1.1,"WHITE_K","WHITE_C")# R6 560R
smd+=hpad(15,32,1.0,1.2,0.95,"RED_B","RED_BASE")    # R7 10k base
smd+=hpad(59,32,1.0,1.2,0.95,"WHITE_B","WHITE_BASE")# R8 10k base
smd+=vpad(17,29,1.2,1.0,0.95,"RED_BASE","GND")      # R9 47k pulldown
smd+=vpad(61,29,1.2,1.0,0.95,"WHITE_BASE","GND")    # R10 47k pulldown
# transistors SOT-23 MMBT3904 (1=B,2=E,3=C): collector single west, emitter NE, base SE
smd+=[(18.9,36,1.0,0.8,"RED_C"),(21.1,36.95,1.0,0.8,"GND"),(21.1,35.05,1.0,0.8,"RED_BASE")]
smd+=[(62.9,36,1.0,0.8,"WHITE_C"),(65.1,36.95,1.0,0.8,"GND"),(65.1,35.05,1.0,0.8,"WHITE_BASE")]

top=[  # pts,width,net
 ([(6.8,9.7),(9.3,9.7),(9.3,10),(10.5,10)],1.0,"VIN"),
 ([(6.8,7.7),(6.8,5.5)],0.8,"GND"),
 ([(14.5,10),(24,10),(24,45.5),(58.9,45.5),(58.9,43)],1.0,"VCC"),
 ([(18.9,45.5),(18.9,43)],0.8,"VCC"),
 ([(54,45.5),(54,44)],0.8,"VCC"),
 ([(28.5,23.905),(24.7,23.905)],0.6,"VCC"),
 ([(19.3,20.095),(17.8,20.095)],0.6,"VCC"),
 ([(19.3,23.905),(17,23.905),(17,26.5)],0.6,"GND"),
 ([(19.3,22.635),(17.8,22.635)],0.5,"TIMING"),
 ([(19.3,21.365),(16.5,21.365)],0.5,"CLK"),
 ([(27.6,21.365),(24.7,21.365)],0.5,"TIMING"),
 ([(29.5,24.95),(29.5,28),(24,28)],0.6,"VCC"),
 ([(19.1,12),(19.1,10)],0.8,"VCC"),([(16.9,12),(15,12)],0.8,"GND"),
 ([(24,8.45),(24,10)],0.8,"VCC"),([(24,6.55),(24,5.5)],0.8,"GND"),
 ([(24.7,22.635),(28,22.635),(28,23.05)],0.5,"DISCH"),
 ([(28,22.635),(28,20.95),(29.5,20.95)],0.5,"DISCH"),
 ([(28,23.05),(29.5,23.05)],0.5,"DISCH"),
 ([(29.5,19.05),(29.5,17),(29.9,17)],0.5,"TIMING"),
 ([(32.1,17),(33,17),(33,14.5)],0.8,"GND"),
 ([(24.7,20.095),(27,20.095),(27,13.5),(30.05,13.5)],0.5,"CTRL"),
 ([(31.95,13.5),(34,13.5)],0.8,"GND"),
 # OR diode inputs from U2 west pins
 ([(45.3,28.945),(42.5,28.945)],0.5,"WHITE_B_A"),
 ([(45.3,27.675),(42.5,27.675)],0.5,"RED_B_A"),
 ([(45.3,26.405),(42.5,26.405)],0.5,"RED_B_A"),
 ([(45.3,22.595),(42.5,22.595)],0.5,"WHITE_B_A"),
 ([(45.3,20.055),(43,20.055),(43,18)],0.6,"GND"),
 # red OR cathodes -> via (bottom route west)
 ([(40.5,27.675),(38,27.675),(38,26.405),(40.5,26.405)],0.5,"RED_B"),
 # white OR cathodes -> north/east to base resistor
 ([(40.5,28.945),(34,28.945),(34,38),(58.05,38),(58.05,32)],0.5,"WHITE_B"),
 ([(40.5,22.595),(34,22.595),(34,28.945)],0.5,"WHITE_B"),
 # U2 RST/EN to GND vias
 ([(50.7,27.675),(54,27.675)],0.6,"GND"),
 ([(50.7,25.135),(54,25.135)],0.6,"GND"),
 # red LED driver
 ([(21.1,43),(21.1,40.6)],0.7,"RED_K"),
 ([(21.1,38.4),(18.9,38.4),(18.9,36)],0.7,"RED_C"),
 ([(15.95,32),(17,32),(17,35.05),(21.1,35.05)],0.5,"RED_BASE"),
 ([(17,29.95),(17,32)],0.5,"RED_BASE"),
 ([(17,28.05),(17,26.5)],0.8,"GND"),
 ([(21.1,36.95),(23,36.95),(23,35.05)],0.8,"GND"),
 # white LED driver
 ([(61.1,43),(61.1,40.6)],0.7,"WHITE_K"),
 ([(61.1,38.4),(62.9,38.4),(62.9,36)],0.7,"WHITE_C"),
 ([(59.95,32),(61,32),(61,35.05),(65.1,35.05)],0.5,"WHITE_BASE"),
 ([(61,29.95),(61,32)],0.5,"WHITE_BASE"),
 ([(61,28.05),(61,26.5)],0.8,"GND"),
 ([(65.1,36.95),(67,36.95),(67,35.05)],0.8,"GND"),
]
bot=[  # signal traces on bottom (GND is pour)
 ([(38,27.04),(12,27.04),(12,32),(14.05,32)],0.5,"RED_B"),
 ([(16.5,21.365),(14,21.365),(14,11.5),(56,11.5),(56,26.405),(50.7,26.405)],0.5,"CLK"),
 ([(54,44),(54,28.945),(50.7,28.945)],0.8,"VCC"),
 ([(17.8,20.095),(17.8,16),(28.5,16),(28.5,23.905)],0.6,"VCC"),
 ([(17.8,22.635),(22,22.635),(22,21.365),(27.6,21.365)],0.5,"TIMING"),
]

# ---- clearance checker (segment crossings, different nets) ----
def seg_int(p1,p2,p3,p4):
    def cr(o,a,b): return (a[0]-o[0])*(b[1]-o[1])-(a[1]-o[1])*(b[0]-o[0])
    d1,d2,d3,d4=cr(p3,p4,p1),cr(p3,p4,p2),cr(p1,p2,p3),cr(p1,p2,p4)
    return ((d1>0)!=(d2>0)) and ((d3>0)!=(d4>0))
for name,traces in [("TOP",top),("BOT",bot)]:
    segs=[]
    for pts,w,net in traces:
        for a,b in zip(pts,pts[1:]): segs.append((a,b,net))
    for i in range(len(segs)):
        for j in range(i+1,len(segs)):
            a,b,n1=segs[i]; c,d_,n2=segs[j]
            if n1!=n2 and seg_int(a,b,c,d_):
                print(f"WARN {name} crossing {n1} {a}-{b} x {n2} {c}-{d_}")

FONT={'A':["010","101","111","101","101"],'B':["110","101","110","101","110"],
'C':["011","100","100","100","011"],'D':["110","101","101","101","110"],
'E':["111","100","110","100","111"],'G':["011","100","101","101","011"],
'I':["111","010","010","010","111"],'J':["001","001","001","101","010"],
'L':["100","100","100","100","111"],'M':["101","111","111","101","101"],
'N':["101","111","111","111","101"],'O':["010","101","101","101","010"],
'R':["110","101","110","101","101"],'S':["011","100","010","001","110"],
'T':["111","010","010","010","010"],'U':["101","101","101","101","111"],
'V':["101","101","101","101","010"],'W':["101","101","111","111","101"],
'X':["101","101","010","101","101"],
'0':["111","101","101","101","111"],'1':["010","110","010","010","111"],
'2':["110","001","010","100","111"],'3':["110","001","010","001","110"],
'5':["111","100","110","001","110"],'.':["000","000","000","000","010"],
'-':["000","000","111","000","000"],'+':["000","010","111","010","000"],
' ':["000","000","000","000","000"]}
def text_rects(s,x,y,px=0.32):
    out=[];cx=x
    for ch in s.upper():
        g=FONT.get(ch,FONT[' '])
        for r,row in enumerate(g):
            for c,bit in enumerate(row):
                if bit=='1': out.append((cx+c*px+px/2,y+(4-r)*px+px/2,px*0.92,px*0.92))
        cx+=4*px
    return out
silk_r=[]
for s,x,y in [("VIN +",2.0,11.6),("GND",8.8,5.4),("J1 5-12V",8.6,15.0),("D1",12.8,13.8),
 ("C1",16.9,14.2),("U1 NE555",18.2,15.2),("U2 CD4017",43.2,12.6),
 ("RED 1X",14.6,46.8),("WHITE X2",54.6,46.8),
 ("R5",24.2,38.6),("R6",64.2,38.6),("Q1",14.6,36.6),("Q2",58.6,36.6),
 ("BEACON SMD RED 1S WHITE DOUBLE",22.0,2.0)]:
    silk_r+=text_rects(s,x,y)
def outline(x1,y1,x2,y2):
    return [([(x1,y1),(x2,y1)],0.15),([(x2,y1),(x2,y2)],0.15),
            ([(x2,y2),(x1,y2)],0.15),([(x1,y2),(x1,y1)],0.15)]
silk_r+=[(21.1,34.15,0.55,0.55),(65.1,34.15,0.55,0.55)]  # Q1/Q2 pin1 dots
silk_l=[]
silk_l+=outline(4.2,6.2,9.4,11.2)
silk_l+=outline(17.9,19.2,26.1,24.8)    # U1 SOIC-8
silk_l+=outline(43.9,18.9,52.1,30.1)    # U2 SOIC-16
silk_l+=outline(10.0,8.4,15.0,11.6)     # D1
silk_l+=outline(17.9,41.9,22.1,44.1); silk_l+=outline(57.9,41.9,62.1,44.1)  # LEDs
silk_r+=[(18.2,24.6,0.55,0.55),(44.2,29.7,0.55,0.55)]  # U1/U2 pin1 dots

def fmt(v): return f"{int(round(v*1_000_000)):07d}"
def gerber_body(elements,aps,order):
    def ap(kind,*dims):
        k=(kind,)+tuple(round(d,4) for d in dims)
        if k not in aps: aps[k]=10+len(order);order.append(k)
        return aps[k]
    body=[]
    for el in elements:
        if el[0]=='line':
            _,pts,w=el;body.append(f"D{ap('C',w)}*")
            body.append(f"X{fmt(pts[0][0])}Y{fmt(pts[0][1])}D02*")
            for p in pts[1:]: body.append(f"X{fmt(p[0])}Y{fmt(p[1])}D01*")
        elif el[0]=='circle':
            _,x,y,d=el;body.append(f"D{ap('C',d)}*");body.append(f"X{fmt(x)}Y{fmt(y)}D03*")
        else:
            _,x,y,w,h=el;body.append(f"D{ap('R',w,h)}*");body.append(f"X{fmt(x)}Y{fmt(y)}D03*")
    return body
def write_gerber(path,elements,polarity="POS"):
    aps={};order=[];body=gerber_body(elements,aps,order)
    with open(path,'w') as f:
        f.write(f"%FSLAX46Y46*%\n%MOMM*%\n%IP{polarity}*%\n")
        for k in order:
            if k[0]=='C': f.write(f"%ADD{aps[k]}C,{k[1]:.4f}*%\n")
            else: f.write(f"%ADD{aps[k]}R,{k[1]:.4f}X{k[2]:.4f}*%\n")
        f.write("\n".join(body)+"\nM02*\n")

top_el=[('line',p,w) for p,w,n in top]+[('circle',x,y,d) for x,y,d,hd,n in th] \
      +[('circle',x,y,0.8) for x,y,n in vias]+[('rect',x,y,w,h) for x,y,w,h,n in smd]
mask_t=[('circle',x,y,d+0.15) for x,y,d,hd,n in th]+[('rect',x,y,w+0.15,h+0.15) for x,y,w,h,n in smd]
mask_b=[('circle',x,y,d+0.15) for x,y,d,hd,n in th]
silk_el=[('line',p,w) for p,w in silk_l]+[('rect',x,y,w,h) for x,y,w,h in silk_r]
write_gerber(f"{GBR}/beacon-smd.GTL",top_el)
write_gerber(f"{GBR}/beacon-smd.GTS",mask_t,"NEG")
write_gerber(f"{GBR}/beacon-smd.GBS",mask_b,"NEG")
write_gerber(f"{GBR}/beacon-smd.GTO",silk_el)
write_gerber(f"{GBR}/beacon-smd.GTP",[('rect',x,y,w,h) for x,y,w,h,n in smd])
write_gerber(f"{GBR}/beacon-smd.GKO",[('line',[(0,0),(W,0),(W,H),(0,H),(0,0)],0.1)])

# bottom: GND pour (region) + LPC clearances + signal traces/pads
clear=[]
for x,y,d,hd,n in th:
    if n!="GND": clear.append(('circle',x,y,d+0.7))
for x,y,n in vias:
    if n!="GND": clear.append(('circle',x,y,0.8+0.7))
for pts,w,n in bot: clear.append(('line',pts,w+0.7))
for x,y in mount: clear.append(('circle',x,y,4.2))
bot_sig=[('line',p,w) for p,w,n in bot]+[('circle',x,y,d) for x,y,d,hd,n in th] \
       +[('circle',x,y,0.8) for x,y,n in vias]
aps={};order=[]
clear_body=gerber_body(clear,aps,order)
sig_body=gerber_body(bot_sig,aps,order)
with open(f"{GBR}/beacon-smd.GBL",'w') as f:
    f.write("%FSLAX46Y46*%\n%MOMM*%\n%IPPOS*%\n")
    for k in order:
        if k[0]=='C': f.write(f"%ADD{aps[k]}C,{k[1]:.4f}*%\n")
        else: f.write(f"%ADD{aps[k]}R,{k[1]:.4f}X{k[2]:.4f}*%\n")
    f.write("%LPD*%\nG36*\n")
    f.write(f"X{fmt(0.5)}Y{fmt(0.5)}D02*\nX{fmt(W-0.5)}Y{fmt(0.5)}D01*\n")
    f.write(f"X{fmt(W-0.5)}Y{fmt(H-0.5)}D01*\nX{fmt(0.5)}Y{fmt(H-0.5)}D01*\n")
    f.write(f"X{fmt(0.5)}Y{fmt(0.5)}D01*\nG37*\n")
    f.write("%LPC*%\n"+"\n".join(clear_body)+"\n")
    f.write("%LPD*%\n"+"\n".join(sig_body)+"\nM02*\n")

def write_drill(path,tools):
    with open(path,'w') as f:
        f.write("M48\n;DRILL file date 2026-12-21\n;FORMAT=3:3 / absolute / metric / decimal\nFMAT,2\nMETRIC,TZ,000.000\n")
        for i,d in enumerate(sorted(tools),1): f.write(f"T{i}C{d:.3f}\n")
        f.write("%\nG90\nG05\n")
        for i,d in enumerate(sorted(tools),1):
            f.write(f"T{i}\n")
            for x,y in tools[d]: f.write(f"X{x:.3f}Y{y:.3f}\n")
        f.write("T0\nM30\n")
pth={}
for x,y,d,hd,n in th: pth.setdefault(hd,[]).append((x,y))
pth[0.4]=[(x,y) for x,y,n in vias]
write_drill(f"{GBR}/beacon-smd-PTH.DRL",pth)
write_drill(f"{GBR}/beacon-smd-NPTH.DRL",{3.2:mount})
with zipfile.ZipFile(f"{BASE}/beacon-smd-gerber-jlc.zip","w",zipfile.ZIP_DEFLATED) as z:
    for fn in sorted(os.listdir(GBR)): z.write(os.path.join(GBR,fn),fn)

bom=[["Designator","Value","Package","Qty","LCSC Part #","Note"],
["J1","5-12V input","JST PH SMD 2P 2.0mm",1,"C160352","B2B-PH-SM4-TB, pin1 VIN+ / pin2 GND, needs PH plug lead"],
["D1","SS14 Schottky","SMA",1,"C2480","Reverse protection, cathode stripe east (toward board centre)"],
["U1","NE555DR","SOIC-8",1,"C7593","Clock ~9.86Hz, pin1 NW (dot)"],
["U2","CD4017BM96","SOIC-16",1,"C11349","Decade counter, pin1 NW (dot)"],
["R1","10k","0805",1,"C17414","555 Ra"],["R2","68k","0805",1,"C17801","555 Rb"],
["C3","1uF >=16V","1206",1,"C13832","555 timing"],
["C1","10uF >=16V","1206",1,"C14860","Input"],["C2","100nF","0805",1,"C49678","Decoupling"],
["C4","10nF","0805",1,"C1710","555 pin5"],
["D2-D5","1N4148W","SOD-123",4,"C81598","Diode OR, cathode (stripe) west, away from U2"],
["Q1/Q2","MMBT3904","SOT-23",2,"C20526","LED drivers, 1=B 2=E 3=C, single pin (collector) west"],
["R7/R8","10k","0805",2,"C17414","Base resistors"],
["R9/R10","47k","0805",2,"C17713","Base pulldown"],
["R5/R6","560 ohm","1206",2,"C17994","LED current limit"],
["LED1","Red LED","1206",1,"C49018","KT-1206 red, anode west"],
["LED2","White LED","1206",1,"C71796","KT-1206W white, anode west"]]
with open(f"{BASE}/BOM.csv","w",newline='',encoding='utf-8-sig') as f: csv.writer(f).writerows(bom)
cent=[["Designator","Mid X","Mid Y","Layer","Rotation"],
["J1",6.8,8.7,"Top",90],["D1",12.5,10,"Top",180],["C1",18,12,"Top",0],
["C2",24,7.5,"Top",90],["U1",22,22,"Top",0],["U2",48,24.5,"Top",0],
["R1",29.5,24,"Top",90],["R2",29.5,20,"Top",90],["C3",31,17,"Top",0],
["C4",31,13.5,"Top",0],["D2",41.5,28.945,"Top",0],["D3",41.5,27.675,"Top",0],
["D4",41.5,26.405,"Top",0],["D5",41.5,22.595,"Top",0],
["LED1",20,43,"Top",0],["LED2",60,43,"Top",0],
["R5",21.1,39.5,"Top",90],["R6",61.1,39.5,"Top",90],
["R7",15,32,"Top",0],["R8",59,32,"Top",0],["R9",17,29,"Top",90],
["R10",61,29,"Top",90],["Q1",20,36,"Top",90],["Q2",64,36,"Top",90]]
with open(f"{BASE}/centroid.csv","w",newline='',encoding='utf-8-sig') as f: csv.writer(f).writerows(cent)
with open(f"{BASE}/README.txt","w",encoding='utf-8') as f:
    f.write("""飞机灯板 全贴片版 (嘉立创 SMT 成品): 红灯每秒1闪, 白灯双闪, 红白不同时亮
板子: 80x50mm, 2层, 建议板厚1.6mm, 4个M3安装孔, 底层GND铺铜, 全部元件贴片
输入: J1 JST PH 2.0mm贴片座, pin1=VIN+ pin2=GND, 5-12V DC, D1防反接
      (成品板需另配PH插头线供电; 也可把线直接焊在J1焊盘上)
时序 (周期约1.01s, NE555时钟9.86Hz + CD4017十进制计数):
  0.00-0.20s 红灯亮 (Q0+Q1)
  0.20-0.51s 全灭
  0.51-0.61s 白灯闪1 (Q5)
  0.61-0.71s 灭
  0.71-0.81s 白灯闪2 (Q7)
  0.81-1.01s 全灭, 然后重复
改速度: 换C3, 0.47uF周期约0.48s, 2.2uF周期约2.2s (红白节奏比例不变)
亮度: 560R限流, 5V约2.5mA柔和, 12V约15mA更亮
下单文件:
  beacon-smd-gerber-jlc.zip  上传嘉立创PCB下单 (含顶层钢网GTP)
  BOM.csv                    SMT贴片时导入, 已带嘉立创/LCSC料号
  centroid.csv               SMT贴片坐标文件 (单位mm, 原点左下角)
下单步骤: 上传Gerber -> 勾选SMT贴片 -> 导入BOM.csv和centroid.csv ->
  在贴片预览里逐个核对元件方向 (U1/U2的1脚圆点在左上, LED阳极朝左,
  D1色环朝右, D2-D5色环朝左, Q1/Q2单脚朝左) -> 确认无误再付款。
注意: 料号按2026-12-21公开资料核对, 库存和基本/扩展库状态以嘉立创
下单页匹配结果为准; 若某料号无货, 在匹配页按相同封装和参数换替代料即可。
本版已修正V2的两个问题 (Q1/Q2引脚顺序、白灯第二次闪走线未连通), 不要用V2下单。
""")

def font(sz):
    for p in ["/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
              "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"]:
        if os.path.exists(p): return ImageFont.truetype(p,sz)
    return ImageFont.load_default()

def draw_board(with_bottom=True,scale=20):
    S=scale;OX=OY=56
    img=Image.new("RGB",(int(W*S+2*OX),int(H*S+2*OY+36)),(24,24,28))
    d=ImageDraw.Draw(img)
    def P(x,y): return (OX+x*S,OY+(H-y)*S)
    d.rounded_rectangle([P(0,H),P(W,0)],radius=16,fill=(16,88,50),outline=(220,220,220),width=3)
    if with_bottom:
        d.rectangle([P(0.5,H-0.5),P(W-0.5,0.5)],fill=(28,70,120))
        for pts,w,n in bot:
            d.line([P(x,y) for x,y in pts],fill=(16,88,50),width=max(3,int((w+0.7)*S*0.8)),joint="curve")
        for pts,w,n in bot:
            d.line([P(x,y) for x,y in pts],fill=(240,190,60),width=max(2,int(w*S*0.8)),joint="curve")
    for pts,w,n in top:
        d.line([P(x,y) for x,y in pts],fill=(240,190,60),width=max(2,int(w*S*0.8)),joint="curve")
    for x,y,w,h,n in smd:
        d.rectangle([P(x-w/2,y+h/2),P(x+w/2,y-h/2)],fill=(232,232,232),outline=(120,120,120))
    for x,y,dd,hd,n in th:
        d.ellipse([P(x-dd/2,y+dd/2),P(x+dd/2,y-dd/2)],fill=(240,200,80),outline=(90,90,90))
        d.ellipse([P(x-hd/2,y+hd/2),P(x+hd/2,y-hd/2)],fill=(30,30,30))
    for x,y,n in vias:
        d.ellipse([P(x-0.4,y+0.4),P(x+0.4,y-0.4)],fill=(240,200,80))
        d.ellipse([P(x-0.2,y+0.2),P(x+0.2,y-0.2)],fill=(30,30,30))
    for x,y in mount:
        d.ellipse([P(x-1.6,y+1.6),P(x+1.6,y-1.6)],fill=(24,24,28),outline=(220,220,220),width=2)
    for pts,w in silk_l: d.line([P(x,y) for x,y in pts],fill=(255,255,255),width=2)
    labels=[("VIN +",2,12.6),("GND",8.8,6.4),("J1 5-12V",8.6,16.0),("D1",12.8,14.8),
      ("C1",16.9,15.2),("U1 NE555",18.2,16.2),("U2 CD4017",43.2,13.6),
      ("RED 1X",14.6,47.8),("WHITE X2",54.6,47.8),("R5",24.2,39.6),("R6",64.2,39.6),
      ("Q1",14.6,37.6),("Q2",58.6,37.6),("BEACON SMD  RED 1S  WHITE DOUBLE",22,3.0)]
    for s,x,y in labels: d.text(P(x,y),s,font=font(21),fill=(255,255,255))
    if with_bottom:
        d.text((OX,img.height-50),"Gold=top copper, blue=bottom GND pour, gold-on-blue=bottom signals",
               font=font(21),fill=(200,200,200))
    return img
draw_board(True).save(f"{BASE}/pcb-preview.png")

# ---- schematic + timing chart ----
img=Image.new("RGB",(1500,980),(255,255,255)); d=ImageDraw.Draw(img)
F,Fs=font(30),font(24)
def line(pts,w=4,col=(20,20,20)): d.line(pts,fill=col,width=w,joint="curve")
def dot(x,y): d.ellipse([x-8,y-8,x+8,y+8],fill=(20,20,20))
d.text((60,34),"Beacon SMD: red 1x/sec, white double-flash, never together (5-12V)",font=font(36),fill=(20,20,20))
# blocks
def block(x1,y1,x2,y2,title,lines):
    d.rectangle([x1,y1,x2,y2],outline=(20,20,20),width=4)
    d.text(((x1+x2)/2,y1+34),title,font=F,fill=(20,20,20),anchor="mm")
    for i,s in enumerate(lines):
        d.text(((x1+x2)/2,y1+86+i*38),s,font=Fs,fill=(60,60,60),anchor="mm")
block(70,220,300,430,"J1 + D1",["5-12V in","SS14 reverse","protection"])
block(380,220,640,430,"U1 NE555",["Ra 10k  Rb 68k","C3 1uF","clock 9.86 Hz"])
block(720,220,1010,430,"U2 CD4017",["10 steps = 1.01 s","Q0+Q1 red","Q5, Q7 white"])
block(1090,220,1430,430,"Drivers + LEDs",["1N4148 diode OR","MMBT3904 x2","560R + 1206 LED x2"])
for x1,x2 in [(300,380),(640,720),(1010,1090)]:
    line([(x1,325),(x2,325)]); d.polygon([(x2-16,313),(x2-16,337),(x2,325)],fill=(20,20,20))
d.text((660,285),"CLK",font=Fs,fill=(20,20,20))
# timing chart: 2 cycles, x 140..1360 for 0..2.02s
d.text((60,500),"Timing (one cycle = 1.01 s, repeats):",font=F,fill=(20,20,20))
x0,x1=200,1380; T=2.02
def tx(t): return x0+(x1-x0)*t/T
for row,(label,col,spans) in enumerate([
    ("RED",(210,30,25),[(0,0.203),(1.014,1.217)]),
    ("WHITE",(120,120,120),[(0.507,0.608),(0.710,0.811),(1.521,1.622),(1.724,1.825)])]):
    y=590+row*130
    d.text((60,y-16),label,font=F,fill=col)
    line([(x0,y+40),(x1,y+40)],3,(160,160,160))
    for a,b in spans:
        d.rectangle([tx(a),y-34,tx(b),y+40],fill=col)
    for t in [0,0.507,1.014,1.521,2.02]:
        line([(tx(t),y+40),(tx(t),y+54)],3,(160,160,160))
for t,s in [(0,"0"),(0.507,"0.51"),(1.014,"1.01"),(1.521,"1.52"),(2.02,"2.02 s")]:
    d.text((tx(t),880),s,font=Fs,fill=(90,90,90),anchor="mm")
d.text((60,925),"Red on 0.20 s each cycle. White: two 0.10 s flashes, 0.10 s apart. Gaps keep red/white from overlapping.",
       font=Fs,fill=(90,90,90))
img.save(f"{BASE}/schematic.png")

# ---- render ----
tex=draw_board(False,scale=24); S=24;OX=OY=56
tex=tex.crop((OX,OY,OX+int(W*S),OY+int(H*S)))
RW,RH=1560,1020
render=Image.new("RGB",(RW,RH),(32,34,40)); bg=ImageDraw.Draw(render)
for i in range(RH):
    c=int(52-26*i/RH); bg.line([(0,i),(RW,i)],fill=(c,c+2,c+8))
quad=[(150,830),(1290,830),(1460,320),(420,320)]
side=ImageDraw.Draw(render)
side.polygon([quad[0],quad[1],(quad[1][0],quad[1][1]+26),(quad[0][0],quad[0][1]+26)],fill=(10,60,34))
side.polygon([quad[1],quad[2],(quad[2][0],quad[2][1]+26),(quad[1][0],quad[1][1]+26)],fill=(8,48,27))
shadow=Image.new("RGBA",(RW,RH),(0,0,0,0))
ImageDraw.Draw(shadow).polygon([(x+30,y+55) for x,y in quad],fill=(0,0,0,120))
render=Image.alpha_composite(render.convert("RGBA"),shadow.filter(ImageFilter.GaussianBlur(25))).convert("RGB")
src=[(0,tex.height),(tex.width,tex.height),(tex.width,0),(0,0)]
def find_coeffs(target,source):
    A=[]
    for (x,y),(u,v) in zip(source,target):
        A.append([x,y,1,0,0,0,-u*x,-u*y]); A.append([0,0,0,x,y,1,-v*x,-v*y])
    return np.linalg.solve(np.array(A,dtype=float),np.array([c for p in target for c in p],dtype=float))
warped=tex.transform((RW,RH),Image.PERSPECTIVE,find_coeffs(src,quad),Image.BICUBIC)
mask=Image.new("L",(RW,RH),0); ImageDraw.Draw(mask).polygon(quad,fill=255)
render.paste(warped,(0,0),mask)
d=ImageDraw.Draw(render,"RGBA")
srcp=[(0,0),(W,0),(W,H),(0,H)]; A=[]
for (x,y),(u,v) in zip(srcp,quad):
    A.append([x,y,1,0,0,0,-u*x,-u*y]); A.append([0,0,0,x,y,1,-v*x,-v*y])
Hm=np.append(np.linalg.solve(np.array(A,dtype=float),
    np.array([c for p in quad for c in p],dtype=float)),1).reshape(3,3)
def M(x,y,z=0):
    v=Hm@np.array([x,y,1.0]); depth=0.55+0.45*(y/H)
    return (v[0]/v[2],v[1]/v[2]-z*13*depth)
def box(x1,y1,x2,y2,h,top,side_c):
    b=[M(x1,y1),M(x2,y1),M(x2,y2),M(x1,y2)]; t=[M(x1,y1,h),M(x2,y1,h),M(x2,y2,h),M(x1,y2,h)]
    d.polygon([b[0],b[1],t[1],t[0]],fill=side_c)
    d.polygon([b[1],b[2],t[2],t[1]],fill=tuple(int(v*0.8) for v in side_c))
    d.polygon(t,fill=top); return t
def shadow_box(x1,y1,x2,y2):
    d.polygon([M(x1+0.7,y1-0.7),M(x2+0.7,y1-0.7),M(x2+0.7,y2-0.7),M(x1+0.7,y2-0.7)],fill=(0,0,0,70))
parts=[(10.2,8.7,14.8,11.3,0.22,(25,25,28)),(16.4,10.9,19.6,13.1,0.16,(190,150,90)),
 (23.2,6.4,24.8,8.6,0.14,(190,150,90)),(28.7,22.9,30.3,25.1,0.14,(30,30,34)),
 (28.7,18.9,30.3,21.1,0.14,(30,30,34)),(29.4,15.9,32.6,18.1,0.16,(190,150,90)),
 (29.9,12.6,32.1,14.4,0.14,(190,150,90)),
 (20.0,37.9,22.2,41.1,0.16,(30,30,34)),(60.0,37.9,62.2,41.1,0.16,(30,30,34)),
 (13.9,31.1,16.1,32.9,0.14,(30,30,34)),(57.9,31.1,60.1,32.9,0.14,(30,30,34)),
 (16.2,27.9,17.8,30.1,0.14,(30,30,34)),(60.2,27.9,61.8,30.1,0.14,(30,30,34)),
 (18.2,34.6,21.8,37.4,0.2,(25,25,30)),(62.2,34.6,65.8,37.4,0.2,(25,25,30))]
for cy in (28.945,27.675,26.405,22.595):
    parts.append((39.8,cy-0.7,43.2,cy+0.7,0.16,(25,25,28)))
for x1,y1,x2,y2,h,tc in parts:
    shadow_box(x1,y1,x2,y2); box(x1,y1,x2,y2,h,tc,tuple(int(v*0.6) for v in tc))
shadow_box(4.4,6.4,9.2,11.0); box(4.4,6.4,9.2,11.0,0.85,(238,236,228),(190,188,178))
for yy in (9.7,7.7):
    p=M(6.8,yy,0.85); d.ellipse([p[0]-7,p[1]-4,p[0]+7,p[1]+4],fill=(200,200,205))
for (x1,y1,x2,y2,label) in [(20.05,19.55,23.95,24.45,"NE555"),(46.05,19.55,49.95,29.45,"CD4017")]:
    shadow_box(x1,y1,x2,y2); box(x1,y1,x2,y2,0.55,(32,32,38),(18,18,24))
    nc=M((x1+x2)/2,y2-0.6,0.56); d.ellipse([nc[0]-20,nc[1]-8,nc[0]+20,nc[1]+8],fill=(18,18,24))
    tp=M((x1+x2)/2,(y1+y2)/2,0.57)
    d.text(tp,label,font=font(24),fill=(225,225,225),anchor="mm")
glow=Image.new("RGBA",(RW,RH),(0,0,0,0)); gd=ImageDraw.Draw(glow)
for cx,col in [(20,(255,40,30,110)),(60,(255,245,220,110))]:
    p=M(cx,43,0.4); gd.ellipse([p[0]-150,p[1]-108,p[0]+150,p[1]+108],fill=col)
render=Image.alpha_composite(render.convert("RGBA"),glow.filter(ImageFilter.GaussianBlur(55))).convert("RGB")
d=ImageDraw.Draw(render,"RGBA")
for cx,base,hi in [(20,(215,28,22),(255,150,130)),(60,(245,242,235),(255,255,255))]:
    shadow_box(cx-1.6,42.2,cx+1.6,43.8)
    box(cx-1.6,42.2,cx+1.6,43.8,0.28,base,tuple(int(v*0.6) for v in base))
    c=M(cx,43,0.3); d.ellipse([c[0]-26,c[1]-14,c[0]+26,c[1]+14],fill=hi+(220,))
d.text((60,945),"Beacon SMD 80x50mm  |  5-12V  |  red 1x/sec, white double-flash, alternating",
       font=font(34),fill=(235,235,235))
render.save(f"{BASE}/render.png")
print("done",sorted(os.listdir(BASE)))
