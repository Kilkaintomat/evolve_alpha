# -*- coding: utf-8 -*-
import numpy as np
import matplotlib as mpl
import matplotlib.pyplot as plt
import matplotlib.font_manager as fm
from matplotlib.gridspec import GridSpec
from matplotlib.lines import Line2D
from matplotlib.patches import Rectangle
from matplotlib.colors import LinearSegmentedColormap
from scipy.stats import spearmanr, pearsonr

for p in ["PTF55F.ttf","PTF75F.ttf","PTF56F.ttf"]:
    fm.fontManager.addfont(f"/usr/share/fonts/truetype/paratype/{p}")
mpl.rcParams.update({
    "font.family":"PT Serif","font.size":13,
    "axes.edgecolor":"#9AA0A6","axes.linewidth":1.0,
    "axes.titlesize":14,"axes.titleweight":"bold","axes.titlecolor":"#1A1A1A",
    "axes.labelcolor":"#1A1A1A","xtick.color":"#444","ytick.color":"#444",
    "xtick.labelsize":11,"ytick.labelsize":11,"text.color":"#1A1A1A","axes.grid":False,
})
INK="#1A1A1A"; GREEN="#2E7D5B"; CRIMS="#C0392B"; GREY="#9AA0A6"
DARK="#264653"; AMBER="#E69500"; LGREEN="#DCEDE5"; LRED="#F6E0DD"; LGREY="#EEF0F1"

def despine(ax,keep=("left","bottom")):
    for s in ("top","right","left","bottom"):
        ax.spines[s].set_visible(s in keep)

def callout(ax,x,y,text,color=GREEN,va="top",ha="left"):
    ax.text(x,y,text,transform=ax.transAxes,va=va,ha=ha,fontsize=12,
            color=INK,bbox=dict(boxstyle="round,pad=0.45",fc="white",ec=color,lw=1.6),zorder=8)

rng=np.random.default_rng(5)

# =====================================================================
# 1. fig_factor_signal
# =====================================================================
names6=["SBER","GAZP","LKOH","ROSN","MGNT","VTBR"]; nb=5
M=rng.normal(0,1,(6,nb)).round(1)
fig=plt.figure(figsize=(11.5,5.0))
gs=GridSpec(1,2,width_ratios=[1.25,1.0],wspace=0.30,left=0.10,right=0.94,top=0.80,bottom=0.10)
axm=fig.add_subplot(gs[0,0])
axm.imshow(np.zeros_like(M),cmap=LinearSegmentedColormap.from_list("g",["#F6F7F8","#F6F7F8"]),aspect="auto")
for i in range(6):
    for j in range(nb):
        last=(j==nb-1)
        if not last:
            axm.text(j,i,f"{M[i,j]:+.1f}",ha="center",va="center",fontsize=11.5,color="#9AA0A6")
axm.add_patch(Rectangle((nb-1.5,-0.5),1,6,fill=True,fc=LGREEN,ec=GREEN,lw=3,zorder=0))
for i in range(6):
    axm.text(nb-1,i,f"{M[i,-1]:+.1f}",ha="center",va="center",fontsize=13,color=INK,fontweight="bold",zorder=3)
axm.set_yticks(range(6)); axm.set_yticklabels(names6,fontsize=12,fontweight="bold")
axm.set_xticks(range(nb)); axm.set_xticklabels([f"t−{nb-1-k}" if k<nb-1 else "t" for k in range(nb)],fontsize=12)
axm.set_title("Фактор: одно число на бумагу каждый бар",loc="left",pad=24)
axm.annotate("берём бар t",(nb-1,-0.62),ha="center",fontsize=12.5,color=GREEN,fontweight="bold")
axm.set_xlim(-0.5,nb-0.5); axm.tick_params(length=0)
for s in axm.spines.values(): s.set_visible(False)

axr=fig.add_subplot(gs[0,1])
col=M[:,-1]; order=np.argsort(-col); snames=[names6[k] for k in order]; sval=col[order]
buckets=np.array([+1,+1,0,0,-1,-1]); cm={+1:GREEN,0:GREY,-1:CRIMS}
y=np.arange(6)[::-1]
axr.axhspan(y[1]-0.5,y[0]+0.5,color=LGREEN,zorder=0)
axr.axhspan(y[3]-0.5,y[2]+0.5,color=LGREY,zorder=0)
axr.axhspan(y[5]-0.5,y[4]+0.5,color=LRED,zorder=0)
for k in range(6):
    s=buckets[k]
    axr.barh(y[k],sval[k],color=cm[s],height=0.55,zorder=3)
    axr.text(0.04 if sval[k]<0 else -0.04,y[k],snames[k],va="center",
             ha="left" if sval[k]<0 else "right",fontsize=12,fontweight="bold",zorder=4)
axr.axvline(0,color="#888",lw=1.2,zorder=2)
xr=col.max()+0.7
axr.text(xr,(y[0]+y[1])/2,"+1\nперевес",ha="center",va="center",fontsize=13,color=GREEN,fontweight="bold")
axr.text(xr,(y[2]+y[3])/2,"0\nнейтр.",ha="center",va="center",fontsize=13,color="#6b7077",fontweight="bold")
axr.text(xr,(y[4]+y[5])/2,"−1\nнедовес",ha="center",va="center",fontsize=13,color=CRIMS,fontweight="bold")
axr.set_yticks([]); axr.set_xticks([]); axr.set_xlim(col.min()-0.6,col.max()+1.2)
axr.set_title("Сигнал: сортируем и режем на 3 класса",loc="left",pad=24)
for s in axr.spines.values(): s.set_visible(False)
fig.text(0.515,0.45,r"$\Rightarrow$",fontsize=30,ha="center",va="center",color=GREEN,fontweight="bold")
fig.suptitle("Альфа-фактор в альфа-сигнал",x=0.10,ha="left",fontsize=16,fontweight="bold")
fig.savefig("fig_factor_signal.pdf",bbox_inches="tight"); fig.savefig("fig_factor_signal.png",dpi=160,bbox_inches="tight"); plt.close(fig)

# =====================================================================
# 2. fig_residualization
# =====================================================================
fig=plt.figure(figsize=(11.5,4.6))
gs=GridSpec(1,2,width_ratios=[1.2,0.9],wspace=0.30,left=0.085,right=0.95,top=0.80,bottom=0.16)
rm=rng.normal(0,1.2,40); beta=1.1; rs=beta*rm+rng.normal(0,0.55,40)
axa=fig.add_subplot(gs[0,0]); despine(axa)
axa.axhline(0,color=LGREY,lw=1); axa.axvline(0,color=LGREY,lw=1)
axa.scatter(rm,rs,s=30,color="#C9CDD1",zorder=2)
xs=np.linspace(rm.min(),rm.max(),50); b1,b0=np.polyfit(rm,rs,1)
axa.plot(xs,b1*xs+b0,color=DARK,lw=2.6,zorder=3)
j=np.argmax(rs-(b1*rm+b0)); px,py=rm[j],rs[j]; ly=b1*px+b0
axa.scatter(px,py,s=150,color=AMBER,edgecolor="#222",lw=1.2,zorder=6)
axa.annotate("",xy=(px,py),xytext=(px,ly),arrowprops=dict(arrowstyle="-|>",color=GREEN,lw=3.2),zorder=5)
axa.text(px+0.20,(py+ly)/2,"альфа\n(остаток)",fontsize=13,color=GREEN,fontweight="bold",va="center",ha="left",bbox=dict(boxstyle="round,pad=0.22",fc="white",ec="none",alpha=0.9),zorder=7)
axa.text(xs[-12],b1*xs[-12]+b0-1.25,r"наклон = $\beta$",fontsize=13,color=DARK,fontweight="bold",bbox=dict(boxstyle="round,pad=0.22",fc="white",ec="none",alpha=0.9),zorder=7)
axa.set_xlabel("ретёрн рынка, %"); axa.set_ylabel("ретёрн бумаги, %")
axa.set_title("Что объясняет рынок, и что остаётся",loc="left",pad=22)
axb=fig.add_subplot(gs[0,1]); despine(axb,keep=("left",))
mkt=1.1; res=1.3
axb.bar(0,mkt,width=0.6,color=GREY,zorder=2); axb.bar(0,res,bottom=mkt,width=0.6,color=GREEN,zorder=2)
axb.text(0,mkt/2,"рынок\n"+r"$\beta\cdot r^{imoex}$",ha="center",va="center",color="white",fontsize=12,fontweight="bold")
axb.text(0,mkt+res/2,"альфа\n"+r"$r^{resid}$",ha="center",va="center",color="white",fontsize=12,fontweight="bold")
axb.annotate("это предсказывает\nфактор",xy=(0.32,mkt+res/2),xytext=(0.7,mkt+res/2),
             fontsize=12,color=GREEN,fontweight="bold",va="center",
             arrowprops=dict(arrowstyle="-|>",color=GREEN,lw=2))
axb.set_xticks([]); axb.set_xlim(-0.6,1.7); axb.set_ylim(0,mkt+res+0.3); axb.set_ylabel("ретёрн, %")
axb.set_title("Доходность = рынок + альфа",loc="left",pad=22)
fig.suptitle("Зачем очищаем от беты: фактор оцениваем по альфе, а не по всей доходности",
             x=0.085,ha="left",fontsize=15,fontweight="bold")
fig.savefig("fig_residualization.pdf",bbox_inches="tight"); fig.savefig("fig_residualization.png",dpi=160,bbox_inches="tight"); plt.close(fig)

# =====================================================================
# 3. fig_ic_rankic
# =====================================================================
N=12; rr=np.random.default_rng(3); f=rr.normal(0,1,N); fwd=0.8*f+rr.normal(0,0.4,N)
fig=plt.figure(figsize=(11.5,4.6))
gs=GridSpec(1,2,wspace=0.22,left=0.08,right=0.965,top=0.80,bottom=0.16)
def panel(ax,fv,title,acc):
    despine(ax); ax.axhline(0,color=LGREY,lw=1); ax.axvline(0,color=LGREY,lw=1)
    ax.scatter(fv,fwd,s=70,color=DARK,alpha=0.85,edgecolor="white",lw=0.8,zorder=3)
    xs=np.linspace(fv.min(),fv.max(),50); b1,b0=np.polyfit(fv,fwd,1)
    ax.plot(xs,b1*xs+b0,color=acc,lw=2.6,zorder=2)
    ax.set_xlabel("значение фактора"); ax.set_ylabel("будущий резид. ретёрн, %")
    ax.set_title(title,loc="left",pad=20)
    return pearsonr(fv,fwd)[0],spearmanr(fv,fwd)[0]
ax1=fig.add_subplot(gs[0,0]); ic1,ric1=panel(ax1,f,"Чистое сечение",GREEN)
callout(ax1,0.04,0.96,f"IC = {ic1:+.2f}\nфактор угадал порядок")
f2=f.copy(); jo=int(np.argmin(np.abs(fwd))); f2[jo]=6.0
ax2=fig.add_subplot(gs[0,1]); ic2,ric2=panel(ax2,f2,"С выбросом",AMBER)
ax2.scatter(f2[jo],fwd[jo],s=170,color=AMBER,edgecolor="#222",lw=1.2,zorder=6)
ax2.annotate("выброс",(f2[jo],fwd[jo]),xytext=(-12,18),textcoords="offset points",
             fontsize=12.5,color="#8a5a00",fontweight="bold",ha="right",
             bbox=dict(boxstyle="round,pad=0.22",fc="white",ec="none",alpha=0.9))
callout(ax2,0.04,0.96,f"Pearson {ic2:+.2f} падает\nRankIC {ric2:+.2f} держится",AMBER)
fig.suptitle("IC и RankIC: корреляция фактора с будущим резидуалом",
             x=0.08,ha="left",fontsize=15,fontweight="bold")
fig.savefig("fig_ic_rankic.pdf",bbox_inches="tight"); fig.savefig("fig_ic_rankic.png",dpi=160,bbox_inches="tight"); plt.close(fig)

# =====================================================================
# 4. fig_signal_pnl
# =====================================================================
n2=72; t=np.arange(n2)
mkt2=np.cumsum(rng.normal(0,0.05,n2)); stock2=1.05*mkt2+np.cumsum(rng.normal(0.02,0.07,n2))
price=300*np.exp(stock2/100); index=100*np.exp(mkt2/100)
rb=np.arange(6,n2,11); sig=np.array([+1,0,-1,+1,+1,0])[:len(rb)]; res=np.array([0.9,0.1,0.7,1.1,0.6,-0.2])[:len(rb)]
step=sig*res; cum=np.concatenate([[0],np.cumsum(step)]); cm={+1:GREEN,0:GREY,-1:CRIMS}; mk={+1:"^",0:"o",-1:"v"}
fig=plt.figure(figsize=(11.0,5.6))
gs=GridSpec(2,1,height_ratios=[1.2,1.0],hspace=0.5,left=0.09,right=0.965,top=0.88,bottom=0.1)
ax=fig.add_subplot(gs[0]); despine(ax); ax.plot(t,price,color=INK,lw=2,zorder=3)
ax2=ax.twinx(); ax2.plot(t,index,color=GREY,lw=1.6,ls=(0,(5,3)))
ax2.set_ylabel("рынок",color=GREY,fontsize=11); ax2.tick_params(labelcolor=GREY,labelsize=10); ax2.spines["top"].set_visible(False)
for k,b in enumerate(rb):
    s=sig[k]; ax.scatter(b,price[b],s=210,marker=mk[s],color=cm[s],edgecolor="white",lw=1.4,zorder=5)
    ax.annotate({1:"+1",0:"0",-1:"−1"}[s],(b,price[b]),textcoords="offset points",
                xytext=(0,18 if s>=0 else -24),ha="center",fontsize=13,fontweight="bold",color=cm[s],
                bbox=dict(boxstyle="round,pad=0.18",fc="white",ec="none",alpha=0.85),zorder=6)
ax.set_title("Сигналы во времени: на каждом ребалансе бумага получает +1, 0 или −1",loc="left",pad=14)
ax.set_xlabel("время (бары)"); ax.set_ylabel("цена, руб."); ax.set_xlim(-1,n2); ax.margins(y=0.24)
axp=fig.add_subplot(gs[1]); despine(axp); xs=np.arange(len(rb)+1)
for k in range(len(rb)):
    axp.bar(k+0.5,step[k],width=0.55,color=GREEN if step[k]>=0 else CRIMS,alpha=0.30,zorder=1)
axp.step(xs,cum,where="post",color=INK,lw=2.4,zorder=3); axp.scatter(xs[1:],cum[1:],s=46,color=INK,zorder=4)
axp.axhline(0,color=LGREY,lw=1)
axp.set_title("PnL = сумма вкладов,  вклад = сигнал × резид. ретёрн",loc="left",pad=12)
axp.set_xlabel("ребаланс"); axp.set_ylabel("кум. PnL, %"); axp.set_xticks(xs)
fig.suptitle("Как из сигналов получается PnL книги long-short",x=0.09,ha="left",fontsize=15,fontweight="bold")
fig.savefig("fig_signal_pnl.pdf",bbox_inches="tight"); fig.savefig("fig_signal_pnl.png",dpi=160,bbox_inches="tight"); plt.close(fig)

# =====================================================================
# 5. fig_ic_decay
# =====================================================================
h=np.array([1,5,10,20,40]); slow=0.052*np.exp(-h/34); fast=0.061*np.exp(-h/6.5)
hl_s=34*np.log(2); hl_f=6.5*np.log(2)
fig2,axd=plt.subplots(figsize=(9.2,4.6)); despine(axd); hh=np.linspace(1,40,200)
axd.plot(hh,0.052*np.exp(-hh/34),color=GREEN,lw=3); axd.plot(hh,0.061*np.exp(-hh/6.5),color=AMBER,lw=3)
axd.scatter(h,slow,color=GREEN,s=55,zorder=4); axd.scatter(h,fast,color=AMBER,s=55,zorder=4)
for x,c,y0,off in [(hl_s,GREEN,0.052,(12,-20)),(hl_f,AMBER,0.061,(10,7))]:
    axd.plot([x,x],[0,y0/2],color=c,ls=":",lw=2); axd.scatter([x],[y0/2],color=c,marker="D",s=55,zorder=5)
    axd.annotate(f"half-life ≈ {x:.0f}",(x,y0/2),textcoords="offset points",xytext=off,fontsize=12.5,color=c,fontweight="bold",
                 bbox=dict(boxstyle="round,pad=0.2",fc="white",ec="none",alpha=0.9),zorder=6)
axd.axhline(0,color=LGREY,lw=1)
axd.set_title("IC-decay: как быстро затухает сила фактора",loc="left",pad=14)
axd.set_xlabel("горизонт прогноза h, баров"); axd.set_ylabel("RankIC"); axd.set_xlim(0,41); axd.set_ylim(0,0.07)
axd.legend(handles=[Line2D([0],[0],color=GREEN,lw=3,label="медленный (моментум): ребаланс реже"),
                    Line2D([0],[0],color=AMBER,lw=3,label="быстрый (reversal): ребаланс чаще")],
           loc="upper right",frameon=False,fontsize=12)
fig2.tight_layout(); fig2.savefig("fig_ic_decay.pdf",bbox_inches="tight"); fig2.savefig("fig_ic_decay.png",dpi=160,bbox_inches="tight"); plt.close(fig2)
print("redesigned figures OK")
