# -*- coding: utf-8 -*-
import numpy as np
import matplotlib as mpl
import matplotlib.pyplot as plt
import matplotlib.font_manager as fm
from matplotlib.gridspec import GridSpec
from matplotlib.lines import Line2D
from scipy.stats import spearmanr, pearsonr

# единый шрифт документа в графиках
for p in ["PTF55F.ttf", "PTF75F.ttf", "PTF56F.ttf"]:
    fm.fontManager.addfont(f"/usr/share/fonts/truetype/paratype/{p}")
mpl.rcParams.update({
    "font.family": "PT Serif", "font.size": 11,
    "axes.edgecolor": "#333333", "axes.linewidth": 0.9,
    "axes.titlesize": 12, "axes.titleweight": "bold", "axes.titlecolor": "#1A1A1A",
    "axes.labelcolor": "#1A1A1A", "xtick.color": "#333333", "ytick.color": "#333333",
    "text.color": "#1A1A1A", "axes.grid": False,
})

INK="#1A1A1A"; GREEN="#2E7D5B"; CRIMS="#C0392B"; GREY="#9AA0A6"
DARK="#264653"; AMBER="#D98A12"; LGREY="#E7E9EC"
rng = np.random.default_rng(7)

# =====================================================================
# ГРАФИК 1: цена + 3 типа сигнала -> IC -> PnL
# =====================================================================
n=96; t=np.arange(n)
mkt=np.cumsum(rng.normal(0,0.045,n)); beta=1.05
stock=beta*mkt+np.cumsum(rng.normal(0.012,0.06,n))
price=300*np.exp(stock/100); index=100*np.exp(mkt/100)
rb=np.arange(6,n,12)
signals=np.array([+1,+1,0,-1,+1,0,-1,+1])
resid=np.array([+0.9,+0.4,+0.1,+0.6,+1.1,-0.2,+0.8,+0.5])
pnl_step=signals*resid; pnl_cum=np.concatenate([[0],np.cumsum(pnl_step)])
col={+1:GREEN,0:GREY,-1:CRIMS}; mk={+1:"^",0:"o",-1:"v"}

names=["SBER","GAZP","LKOH","GMKN","NVTK","ROSN","TATN","SIBN","MGNT",
       "MOEX","NLMK","CHMF","MAGN","RUAL","VTBR","SVCB","X5","TSCG"]
N=len(names); f=rng.normal(0,1,N); fwd=0.55*f+rng.normal(0,0.85,N)
ic=pearsonr(f,fwd)[0]; ricc=spearmanr(f,fwd)[0]; hl=names.index("SBER")

fig=plt.figure(figsize=(10.6,7.4))
gs=GridSpec(2,2,figure=fig,height_ratios=[1.05,0.95],hspace=0.42,wspace=0.26,
            left=0.075,right=0.975,top=0.92,bottom=0.085)
ax=fig.add_subplot(gs[0,:])
ax.plot(t,price,color=INK,lw=1.7,zorder=3)
ax2=ax.twinx(); ax2.plot(t,index,color=GREY,lw=1.4,ls=(0,(5,3)),zorder=2)
ax2.set_ylabel("Индекс IMOEX, ребейз 100",color=GREY,fontsize=9.5)
ax2.tick_params(axis="y",labelcolor=GREY,labelsize=8.5)
for k,b in enumerate(rb):
    s=signals[k]
    ax.scatter(b,price[b],s=150,marker=mk[s],color=col[s],edgecolor="white",lw=1.1,zorder=5)
    ax.annotate({1:"+1",0:"0",-1:"−1"}[s],(b,price[b]),textcoords="offset points",
                xytext=(0,12 if s>=0 else -18),ha="center",fontsize=9.5,fontweight="bold",color=col[s])
    ax.axvline(b,color=LGREY,lw=1.0,zorder=0)
ax.set_title("Один инструмент во времени: цена, рынок и альфа-сигналы в точках ребаланса",loc="left")
ax.set_xlabel("5-минутные бары торговой сессии"); ax.set_ylabel("Цена инструмента, руб.")
ax.set_xlim(-1,n); ax.margins(y=0.12)
leg=[Line2D([0],[0],marker="^",color="white",markerfacecolor=GREEN,markersize=11,label="+1  перевес: ждём опережения рынка"),
     Line2D([0],[0],marker="o",color="white",markerfacecolor=GREY,markersize=11,label="  0  нейтрально: ставки нет"),
     Line2D([0],[0],marker="v",color="white",markerfacecolor=CRIMS,markersize=11,label="−1  недовес: ждём отставания")]
ax.legend(handles=leg,loc="lower left",frameon=True,framealpha=0.93,edgecolor="#d8dadd",
          fontsize=8.8,handletextpad=0.4,labelspacing=0.3,borderpad=0.5)

axc=fig.add_subplot(gs[1,0])
axc.axhline(0,color=LGREY,lw=1); axc.axvline(0,color=LGREY,lw=1)
axc.scatter(f,fwd,s=46,color=INK,alpha=0.72,zorder=3,edgecolor="white",lw=0.6)
axc.scatter(f[hl],fwd[hl],s=120,color=AMBER,edgecolor="#222",lw=1.0,zorder=4)
axc.annotate(names[hl],(f[hl],fwd[hl]),textcoords="offset points",xytext=(8,6),fontsize=9.5,fontweight="bold",color="#7a4d00")
xs=np.linspace(f.min(),f.max(),50); b1,b0=np.polyfit(f,fwd,1)
axc.plot(xs,b1*xs+b0,color=GREEN,lw=1.8,zorder=2)
axc.set_title("Один бар по сечению: откуда берётся IC",loc="left")
axc.set_xlabel("Значение фактора $f_i$ по 18 именам"); axc.set_ylabel("Форвардный резид. ретёрн, %")
axc.text(0.03,0.96,f"IC (Pearson) = {ic:+.2f}\nRankIC (Spearman) = {ricc:+.2f}",
         transform=axc.transAxes,va="top",ha="left",fontsize=9.5,
         bbox=dict(boxstyle="round,pad=0.4",fc="white",ec=GREEN,lw=1.2))
axc.text(0.97,0.06,"IC фактора есть среднее\nтаких баровых IC по времени",transform=axc.transAxes,
         va="bottom",ha="right",fontsize=8.3,style="italic",color="#555")

axp=fig.add_subplot(gs[1,1]); xst=np.arange(len(rb)+1)
axp.step(xst,pnl_cum,where="post",color=INK,lw=2.0,zorder=3)
axp.scatter(xst[1:],pnl_cum[1:],s=30,color=INK,zorder=4)
for k in range(len(rb)):
    axp.bar(k+0.5,pnl_step[k],width=0.6,color=GREEN if pnl_step[k]>=0 else CRIMS,alpha=0.32,zorder=1)
axp.axhline(0,color=LGREY,lw=1)
axp.set_title("Цепочка сигналов даёт PnL книги long-short",loc="left")
axp.set_xlabel("Период удержания (точка ребаланса)"); axp.set_ylabel("Кум. резид. PnL, %")
axp.set_xticks(xst)
axp.text(0.03,0.96,"вклад периода = сигнал × резид. ретёрн\nPnL = сумма вкладов",
         transform=axp.transAxes,va="top",ha="left",fontsize=8.6,color="#555")
axp.legend(handles=[Line2D([0],[0],marker="s",color="white",markerfacecolor=GREEN,markersize=10,label="вклад > 0 (ставка совпала)"),
                    Line2D([0],[0],marker="s",color="white",markerfacecolor=CRIMS,markersize=10,label="вклад < 0 (ставка не совпала)")],
           loc="lower right",frameon=False,fontsize=8)
fig.suptitle("От цепочки альфа-сигналов к метрикам качества: сигнал, IC, PnL",
             x=0.075,ha="left",fontsize=13.5,fontweight="bold",color="#1b1b1b")
fig.savefig("fig_signal_pnl_ic.pdf",bbox_inches="tight")
fig.savefig("fig_signal_pnl_ic.png",dpi=170,bbox_inches="tight"); plt.close(fig)

# =====================================================================
# ГРАФИК 2: IC-decay и half-life
# =====================================================================
h=np.array([1,5,10,20,40])
slow=0.052*np.exp(-h/34.0)          # медленный фактор (моментум)
fast=0.061*np.exp(-h/6.5)           # быстрый фактор (reversal)
def halflife(tau): return tau*np.log(2)
hl_slow=halflife(34.0); hl_fast=halflife(6.5)

fig2,axd=plt.subplots(figsize=(8.4,4.5))
hh=np.linspace(1,40,200)
axd.plot(hh,0.052*np.exp(-hh/34.0),color=GREEN,lw=2.0,zorder=2)
axd.plot(hh,0.061*np.exp(-hh/6.5),color=AMBER,lw=2.0,zorder=2)
axd.scatter(h,slow,color=GREEN,s=40,zorder=3); axd.scatter(h,fast,color=AMBER,s=40,zorder=3)
# half-life vertical markers
for x,c,y0 in [(hl_slow,GREEN,0.052),(hl_fast,AMBER,0.061)]:
    axd.plot([x,x],[0,y0/2],color=c,ls=":",lw=1.4,zorder=1)
    axd.scatter([x],[y0/2],color=c,marker="D",s=34,zorder=4)
    axd.annotate(f"half-life ≈ {x:.0f}",(x,y0/2),textcoords="offset points",
                 xytext=(8,2),fontsize=9.5,color=c,fontweight="bold")
axd.axhline(0,color=LGREY,lw=1)
axd.set_title("IC-decay: как быстро затухает предсказательная сила фактора",loc="left")
axd.set_xlabel("Горизонт прогноза h, баров"); axd.set_ylabel("RankIC на горизонте h")
axd.set_xlim(0,41); axd.set_ylim(0,0.068)
axd.legend(handles=[Line2D([0],[0],color=GREEN,lw=2.4,label="медленный фактор (моментум): ребаланс реже"),
                    Line2D([0],[0],color=AMBER,lw=2.4,label="быстрый фактор (reversal): ребаланс чаще")],
           loc="upper right",frameon=False,fontsize=9.5)
axd.text(0.985,0.46,"half-life = горизонт, на котором\nRankIC падает вдвое; задаёт\nчастоту ребаланса по данным",
         transform=axd.transAxes,va="top",ha="right",fontsize=8.6,style="italic",color="#555")
fig2.tight_layout()
fig2.savefig("fig_ic_decay.pdf",bbox_inches="tight")
fig2.savefig("fig_ic_decay.png",dpi=170,bbox_inches="tight"); plt.close(fig2)
print("charts OK; hl_slow=%.1f hl_fast=%.1f"%(hl_slow,hl_fast))
