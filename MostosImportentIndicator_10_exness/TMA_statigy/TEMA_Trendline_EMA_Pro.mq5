//+------------------------------------------------------------------+
//|                                       TEMA_Trendline_EMA_Pro.mq5 |
//|              TEMA Trendline EMA Strategy PRO  -  native MQL5     |
//|                                                                  |
//|  Standalone MetaTrader 5 indicator (Exness MT5 or any broker).   |
//|  Engine: three EMAs (9/13/21), automatic swing-high / swing-low  |
//|  trendlines, trendline breakout + EMA cross/alignment + candle   |
//|  confirmation -> BUY / SELL signals with Entry / SL / TP, three  |
//|  trading modes, on-chart dashboard, alerts.                      |
//|                                                                  |
//|  Non-repainting design                                           |
//|  * The engine runs once per CLOSED bar (index rates_total-2 and  |
//|    older). The forming bar is never used for pivots, breakouts,  |
//|    crosses or signals.                                           |
//|  * A swing point at bar P is confirmed only after PivotRight     |
//|    more bars have closed (confirmation delay = PivotRight bars). |
//|  * Trendlines are built from confirmed pivots only; a line's     |
//|    anchors never move. A broken line is cut at the break bar.    |
//|  * Every signal is stamped on the bar where it was decided and   |
//|    is never removed or moved by later data (only the optional    |
//|    "latest only" / "max signals" housekeeping deletes objects).  |
//|  * Incremental calculation through prev_calculated; a full       |
//|    rebuild happens only when the terminal reloads history.       |
//+------------------------------------------------------------------+
#property copyright   "TEMA Trendline EMA Strategy PRO"
#property link        ""
#property version     "1.00"
#property description "TEMA Trendline EMA Strategy PRO: EMA 9/13/21 + automatic swing trendlines."
#property description "BUY = bearish trendline breakout + EMA 9/13 cross up + alignment + bullish candle."
#property description "SELL = bullish trendline breakdown + EMA 9/13 cross down + alignment + bearish candle."
#property description "Closed-bar engine (non-repainting), dashboard, Entry/SL/TP levels, alerts."
#property indicator_chart_window
#property indicator_buffers 12
#property indicator_plots   10

//--- plot 1..3 : EMA lines
#property indicator_label1  "EMA Fast"
#property indicator_type1   DRAW_LINE
#property indicator_color1  clrDodgerBlue
#property indicator_width1  1
#property indicator_label2  "EMA Mid"
#property indicator_type2   DRAW_LINE
#property indicator_color2  clrRed
#property indicator_width2  1
#property indicator_label3  "EMA Slow"
#property indicator_type3   DRAW_LINE
#property indicator_color3  clrWhite
#property indicator_width3  1
//--- plot 4 : EMA zone (fill between fast and slow EMA)
#property indicator_label4  "EMA Zone Fast;EMA Zone Slow"
#property indicator_type4   DRAW_FILLING
#property indicator_color4  clrGreen,clrRed
//--- plot 5..6 : signal arrows
#property indicator_label5  "BUY"
#property indicator_type5   DRAW_ARROW
#property indicator_color5  clrLime
#property indicator_width5  1
#property indicator_label6  "SELL"
#property indicator_type6   DRAW_ARROW
#property indicator_color6  clrRed
#property indicator_width6  1
//--- plot 7..10 : data-window values
#property indicator_label7  "Signal (+1 BUY / -1 SELL)"
#property indicator_type7   DRAW_NONE
#property indicator_label8  "Entry"
#property indicator_type8   DRAW_NONE
#property indicator_label9  "Stop Loss"
#property indicator_type9   DRAW_NONE
#property indicator_label10 "Take Profit"
#property indicator_type10  DRAW_NONE

//+------------------------------------------------------------------+
//| Enumerations                                                     |
//+------------------------------------------------------------------+
enum ENUM_TRADE_MODE
  {
   MODE_AGGRESSIVE   = 0, // Aggressive  (breakout + EMA confirmation)
   MODE_STANDARD     = 1, // Standard    (breakout + alignment + candle)
   MODE_CONSERVATIVE = 2  // Conservative(breakout + alignment + retrace + candle)
  };
enum ENUM_ENTRY_MODE
  {
   ENTRY_CLOSE   = 0, // Confirmed candle close
   ENTRY_RETRACE = 1  // EMA retracement entry
  };
enum ENUM_SL_MODE
  {
   SL_CANDLE = 0, // Breakout candle low / high
   SL_ATR    = 1, // ATR based
   SL_FIXED  = 2  // Fixed points
  };
enum ENUM_RET_EMA
  {
   RET_FAST = 0, // EMA Fast (9)
   RET_MID  = 1  // EMA Mid (13)
  };

//+------------------------------------------------------------------+
//| Inputs                                                           |
//+------------------------------------------------------------------+
input group "1. General Settings"
input ENUM_TRADE_MODE InpMode            = MODE_STANDARD;   // Trading mode
input int             InpMaxBars         = 5000;            // Bars to calculate (0 = all history)
input bool            InpRequirePrevTrend= true;            // Require previous trend (bear before BUY / bull before SELL)
input int             InpTrendLookback   = 30;              // Previous-trend lookback (bars)

input group "2. EMA Settings"
input int             InpEmaFastPeriod   = 9;               // EMA Fast period
input int             InpEmaMidPeriod    = 13;              // EMA Mid period
input int             InpEmaSlowPeriod   = 21;              // EMA Slow period
input ENUM_APPLIED_PRICE InpEmaPrice     = PRICE_CLOSE;     // EMA applied price
input bool            InpShowEmaFast     = true;            // Show EMA Fast
input bool            InpShowEmaMid      = true;            // Show EMA Mid
input bool            InpShowEmaSlow     = true;            // Show EMA Slow
input int             InpEmaWidth        = 1;               // EMA line width
input bool            InpShowEmaZone     = true;            // Show EMA zone (fill fast..slow)

input group "3. Trendline Settings"
input int             InpPivotLeft       = 3;               // Pivot left bars
input int             InpPivotRight      = 3;               // Pivot right bars (confirmation delay)
input bool            InpShowTrendlines  = true;            // Show trendlines
input int             InpTLMaxSpan       = 300;             // Max bars between the two anchors
input int             InpTLMaxAge        = 500;             // Trendline expires after N bars without break
input int             InpTLBreakPts      = 0;               // Breakout buffer (points beyond the line)
input bool            InpTLKeepBroken    = true;            // Keep broken trendlines on chart
input bool            InpTLKeepReplaced  = false;           // Keep replaced (superseded) trendlines
input int             InpTLMaxLines      = 10;              // Max historical trendlines kept
input int             InpTLWidth         = 1;               // Trendline width
input ENUM_LINE_STYLE InpTLStyle         = STYLE_SOLID;     // Trendline style

input group "4. Signal Settings"
input bool            InpRequireCross    = true;            // Require EMA 9/13 cross near the breakout
input int             InpBreakWindow     = 10;              // Bars allowed between breakout and confirmation
input bool            InpShowHistorical  = true;            // Show historical signals
input bool            InpLatestOnly      = false;           // Show latest signal only
input int             InpMaxSignals      = 50;              // Max historical signals kept
input bool            InpShowArrows      = true;            // Show signal arrows
input int             InpArrowSize       = 1;               // Signal arrow size (1..5)
input bool            InpShowLabels      = true;            // Show BUY / SELL text labels
input bool            InpShowSignalInfo  = true;            // Show Entry / SL / TP / RR text under label
input int             InpLabelFont       = 8;               // Label font size

input group "5. Entry Settings"
input ENUM_ENTRY_MODE InpEntryMode       = ENTRY_CLOSE;     // Entry mode
input ENUM_RET_EMA    InpRetraceEma      = RET_FAST;        // Retracement EMA
input int             InpRetraceWindow   = 10;              // Bars allowed for the retracement
input bool            InpShowEntryLine   = true;            // Show Entry line
input bool            InpShowSLLine      = true;            // Show Stop Loss line
input bool            InpShowTPLine      = true;            // Show Take Profit line
input int             InpLevelLen        = 20;              // Level line length (bars)
input int             InpLevelWidth      = 1;               // Level line width
input ENUM_LINE_STYLE InpLevelStyle      = STYLE_DOT;       // Level line style

input group "6. Risk Management"
input double          InpRR              = 1.5;             // Risk : Reward (TP = SL distance x RR)
input ENUM_SL_MODE    InpSLMode          = SL_CANDLE;       // Stop Loss mode
input int             InpSLBufferPts     = 0;               // Stop Loss buffer (points)
input int             InpATRPeriod       = 14;              // ATR period (ATR mode)
input double          InpATRMult         = 1.5;             // ATR multiplier (ATR mode)
input int             InpFixedSLPts      = 500;             // Fixed Stop Loss (points, Fixed mode)
input int             InpMinSLPts        = 20;              // Minimum Stop Loss distance (points)

input group "7. Colors & Visual Settings"
input color           InpColEmaFast      = clrDodgerBlue;   // EMA Fast color (Blue)
input color           InpColEmaMid       = clrRed;          // EMA Mid color (Red)
input color           InpColEmaSlow      = clrWhite;        // EMA Slow color (White)
input color           InpColTLBull       = clrLime;         // Bullish trendline color
input color           InpColTLBear       = clrRed;          // Bearish trendline color
input color           InpColArrowBuy     = clrLime;         // BUY arrow color
input color           InpColArrowSell    = clrRed;          // SELL arrow color
input color           InpColLabelBuy     = clrLime;         // BUY label color
input color           InpColLabelSell    = clrRed;          // SELL label color
input color           InpColEntry        = clrYellow;       // Entry line color
input color           InpColSL           = clrRed;          // Stop Loss line color
input color           InpColTP           = clrLime;         // Take Profit line color
input color           InpColZoneBull     = clrGreen;        // Bullish EMA zone color
input color           InpColZoneBear     = clrRed;          // Bearish EMA zone color

input group "8. Dashboard Settings"
input bool            InpShowDash        = true;            // Show dashboard
input ENUM_BASE_CORNER InpDashCorner     = CORNER_LEFT_UPPER; // Dashboard corner
input int             InpDashX           = 10;              // Dashboard X offset
input int             InpDashY           = 25;              // Dashboard Y offset
input int             InpDashWidth       = 250;             // Dashboard width (px)
input int             InpDashRowH        = 16;              // Dashboard row height (px)
input int             InpDashFont        = 8;               // Dashboard font size
input string          InpDashFontName    = "Arial";         // Dashboard font
input color           InpColDashBg       = C'40,40,40';     // Dashboard background (Dark Gray)
input color           InpColDashBorder   = clrDimGray;      // Dashboard border
input color           InpColDashText     = clrWhite;        // Dashboard text color
input color           InpColDashBull     = clrLime;         // Dashboard bullish color
input color           InpColDashBear     = clrRed;          // Dashboard bearish color

input group "9. Alert Settings"
input bool            InpAlertsOn        = true;            // Alerts ON / OFF
input bool            InpAlertPopup      = true;            // Popup alert
input bool            InpAlertPush       = false;           // Push notification
input bool            InpAlertSound      = true;            // Sound alert
input string          InpAlertSoundFile  = "alert.wav";     // Sound file
input bool            InpAlertSignals    = true;            // Alert: BUY / SELL signal
input bool            InpAlertEmaCross   = true;            // Alert: EMA 9/13 crossover
input bool            InpAlertTLBreak    = true;            // Alert: trendline breakout / breakdown
input bool            InpAlertSLTP       = true;            // Alert: Stop Loss / Take Profit hit

//+------------------------------------------------------------------+
//| Buffers                                                          |
//+------------------------------------------------------------------+
double BufFast[], BufMid[], BufSlow[];
double BufFillA[], BufFillB[];
double BufBuy[], BufSell[];
double BufSig[], BufEntry[], BufSL[], BufTP[];
double BufATR[];

//+------------------------------------------------------------------+
//| Globals                                                          |
//+------------------------------------------------------------------+
#define PFX "TEMA_"
#define DASH_ROWS 18

int      hFast = INVALID_HANDLE, hMid = INVALID_HANDLE, hSlow = INVALID_HANDLE, hATR = INVALID_HANDLE;
int      gPivL, gPivR, gWarmup;
string   gShort;

// alert event ids
enum ENUM_EVT { EVT_BUY=0, EVT_SELL, EVT_XUP, EVT_XDN, EVT_BRK_UP, EVT_BRK_DN, EVT_SL, EVT_TP, EVT_COUNT };
datetime gLastAlert[EVT_COUNT];

struct Pivot
  {
   int      bar;
   datetime time;
   double   price;
  };
Pivot gSH[], gSL[];

struct TrendLine
  {
   bool     exists;
   bool     active;     // unbroken, still valid
   int      b1, b2;
   datetime t1, t2;
   double   p1, p2;
   int      npts;
   int      endBar;     // break / retire bar (-1 while active)
   string   name;
   string   state;      // text for dashboard
  };
TrendLine gBearTL, gBullTL;
string    gTLHist[];   // names of historical trendline objects (FIFO)

struct Pending
  {
   bool     on;
   int      dir;        // +1 BUY, -1 SELL
   int      breakBar;
   datetime breakTime;
   double   refLow, refHigh;
   int      stage;      // 0 = await EMA confirmation, 1 = await retracement entry
   int      stageBar;
   bool     touched;
   double   retLow, retHigh;
  };
Pending gPend;

struct Signal
  {
   int      bar;
   datetime time;
   int      dir;
   double   entry, sl, tp;
   int      status;     // 0 open, 1 TP hit, 2 SL hit
   bool     drawn;
   string   tag;
  };
Signal gSig[];

int      gLastCrossUp = -1, gLastCrossDn = -1;
int      gLastBullAlign = -1, gLastBearAlign = -1;
int      gLastBar = -1;      // last closed bar processed
string   gLastSkipReason = "";

//+------------------------------------------------------------------+
//| Small helpers                                                    |
//+------------------------------------------------------------------+
string Px(const double v) { return DoubleToString(v, _Digits); }
string TfName()           { return StringSubstr(EnumToString(_Period), 7); }

void ObjCommon(const string name)
  {
   ObjectSetInteger(0, name, OBJPROP_SELECTABLE, false);
   ObjectSetInteger(0, name, OBJPROP_SELECTED, false);
   ObjectSetInteger(0, name, OBJPROP_HIDDEN, true);
  }

void DoAlert(const ENUM_EVT evt, const string msg, const datetime t)
  {
   if(!InpAlertsOn) return;
   if(gLastAlert[evt] == t) return;              // one alert per event per candle
   gLastAlert[evt] = t;
   string full = _Symbol + " " + TfName() + " | " + msg;
   if(InpAlertPopup) Alert(full);
   if(InpAlertPush)  SendNotification(full);
   if(InpAlertSound) PlaySound(InpAlertSoundFile);
   Print("[TEMA] ", full);
  }

//+------------------------------------------------------------------+
//| Init                                                             |
//+------------------------------------------------------------------+
int OnInit()
  {
   if(InpEmaFastPeriod < 1 || InpEmaMidPeriod < 1 || InpEmaSlowPeriod < 1)
     { Print("EMA periods must be >= 1"); return INIT_PARAMETERS_INCORRECT; }
   if(InpRR <= 0.0) { Print("Risk:Reward must be > 0"); return INIT_PARAMETERS_INCORRECT; }
   gPivL = MathMax(1, InpPivotLeft);
   gPivR = MathMax(1, InpPivotRight);
   gWarmup = MathMax(MathMax(InpEmaSlowPeriod, InpEmaMidPeriod), InpEmaFastPeriod) * 3;
   gWarmup = MathMax(gWarmup, gPivL + gPivR + 2);
   gWarmup = MathMax(gWarmup, InpATRPeriod + 2);
   gWarmup = MathMax(gWarmup, InpTrendLookback + 2);

   hFast = iMA(_Symbol, _Period, InpEmaFastPeriod, 0, MODE_EMA, InpEmaPrice);
   hMid  = iMA(_Symbol, _Period, InpEmaMidPeriod,  0, MODE_EMA, InpEmaPrice);
   hSlow = iMA(_Symbol, _Period, InpEmaSlowPeriod, 0, MODE_EMA, InpEmaPrice);
   hATR  = iATR(_Symbol, _Period, MathMax(1, InpATRPeriod));
   if(hFast == INVALID_HANDLE || hMid == INVALID_HANDLE || hSlow == INVALID_HANDLE || hATR == INVALID_HANDLE)
     { Print("Failed to create indicator handles"); return INIT_FAILED; }

   SetIndexBuffer(0, BufFast,  INDICATOR_DATA);
   SetIndexBuffer(1, BufMid,   INDICATOR_DATA);
   SetIndexBuffer(2, BufSlow,  INDICATOR_DATA);
   SetIndexBuffer(3, BufFillA, INDICATOR_DATA);
   SetIndexBuffer(4, BufFillB, INDICATOR_DATA);
   SetIndexBuffer(5, BufBuy,   INDICATOR_DATA);
   SetIndexBuffer(6, BufSell,  INDICATOR_DATA);
   SetIndexBuffer(7, BufSig,   INDICATOR_DATA);
   SetIndexBuffer(8, BufEntry, INDICATOR_DATA);
   SetIndexBuffer(9, BufSL,    INDICATOR_DATA);
   SetIndexBuffer(10, BufTP,   INDICATOR_DATA);
   SetIndexBuffer(11, BufATR,  INDICATOR_CALCULATIONS);

   int w = MathMax(1, InpEmaWidth);
   PlotIndexSetInteger(0, PLOT_DRAW_TYPE, InpShowEmaFast ? DRAW_LINE : DRAW_NONE);
   PlotIndexSetInteger(1, PLOT_DRAW_TYPE, InpShowEmaMid  ? DRAW_LINE : DRAW_NONE);
   PlotIndexSetInteger(2, PLOT_DRAW_TYPE, InpShowEmaSlow ? DRAW_LINE : DRAW_NONE);
   PlotIndexSetInteger(0, PLOT_LINE_COLOR, InpColEmaFast);
   PlotIndexSetInteger(1, PLOT_LINE_COLOR, InpColEmaMid);
   PlotIndexSetInteger(2, PLOT_LINE_COLOR, InpColEmaSlow);
   PlotIndexSetInteger(0, PLOT_LINE_WIDTH, w);
   PlotIndexSetInteger(1, PLOT_LINE_WIDTH, w);
   PlotIndexSetInteger(2, PLOT_LINE_WIDTH, w);
   PlotIndexSetString(0, PLOT_LABEL, "EMA " + IntegerToString(InpEmaFastPeriod));
   PlotIndexSetString(1, PLOT_LABEL, "EMA " + IntegerToString(InpEmaMidPeriod));
   PlotIndexSetString(2, PLOT_LABEL, "EMA " + IntegerToString(InpEmaSlowPeriod));

   PlotIndexSetInteger(3, PLOT_DRAW_TYPE, InpShowEmaZone ? DRAW_FILLING : DRAW_NONE);
   PlotIndexSetInteger(3, PLOT_LINE_COLOR, 0, InpColZoneBull);
   PlotIndexSetInteger(3, PLOT_LINE_COLOR, 1, InpColZoneBear);

   int asz = MathMin(5, MathMax(1, InpArrowSize));
   PlotIndexSetInteger(5, PLOT_DRAW_TYPE, InpShowArrows ? DRAW_ARROW : DRAW_NONE);
   PlotIndexSetInteger(6, PLOT_DRAW_TYPE, InpShowArrows ? DRAW_ARROW : DRAW_NONE);
   PlotIndexSetInteger(5, PLOT_ARROW, 233);
   PlotIndexSetInteger(6, PLOT_ARROW, 234);
   PlotIndexSetInteger(5, PLOT_ARROW_SHIFT, 10);
   PlotIndexSetInteger(6, PLOT_ARROW_SHIFT, -10);
   PlotIndexSetInteger(5, PLOT_LINE_WIDTH, asz);
   PlotIndexSetInteger(6, PLOT_LINE_WIDTH, asz);
   PlotIndexSetInteger(5, PLOT_LINE_COLOR, InpColArrowBuy);
   PlotIndexSetInteger(6, PLOT_LINE_COLOR, InpColArrowSell);

   for(int p = 0; p < 10; p++)
     {
      PlotIndexSetDouble(p, PLOT_EMPTY_VALUE, (p >= 5) ? 0.0 : EMPTY_VALUE);
      PlotIndexSetInteger(p, PLOT_DRAW_BEGIN, gWarmup);
     }

   gShort = "TEMA TL-EMA PRO (" + IntegerToString(InpEmaFastPeriod) + "/" +
            IntegerToString(InpEmaMidPeriod) + "/" + IntegerToString(InpEmaSlowPeriod) + ")";
   IndicatorSetString(INDICATOR_SHORTNAME, gShort);
   IndicatorSetInteger(INDICATOR_DIGITS, _Digits);

   ResetState();
   DashCreate();
   return INIT_SUCCEEDED;
  }

//+------------------------------------------------------------------+
//| Deinit                                                           |
//+------------------------------------------------------------------+
void OnDeinit(const int reason)
  {
   if(hFast != INVALID_HANDLE) IndicatorRelease(hFast);
   if(hMid  != INVALID_HANDLE) IndicatorRelease(hMid);
   if(hSlow != INVALID_HANDLE) IndicatorRelease(hSlow);
   if(hATR  != INVALID_HANDLE) IndicatorRelease(hATR);
   hFast = hMid = hSlow = hATR = INVALID_HANDLE;
   ObjectsDeleteAll(0, PFX);
   ChartRedraw();
  }

//+------------------------------------------------------------------+
//| State reset (full recalculation)                                 |
//+------------------------------------------------------------------+
void ResetState()
  {
   ArrayResize(gSH, 0);
   ArrayResize(gSL, 0);
   ArrayResize(gSig, 0);
   ArrayResize(gTLHist, 0);
   ZeroMemory(gBearTL);
   ZeroMemory(gBullTL);
   gBearTL.endBar = -1; gBullTL.endBar = -1;
   gBearTL.state = "none"; gBullTL.state = "none";
   ZeroMemory(gPend);
   gLastCrossUp = gLastCrossDn = -1;
   gLastBullAlign = gLastBearAlign = -1;
   gLastBar = -1;
   gLastSkipReason = "";
   for(int k = 0; k < EVT_COUNT; k++) gLastAlert[k] = 0;
  }

//+------------------------------------------------------------------+
//| Main calculation                                                 |
//+------------------------------------------------------------------+
int OnCalculate(const int rates_total,
                const int prev_calculated,
                const datetime &time[],
                const double &open[],
                const double &high[],
                const double &low[],
                const double &close[],
                const long &tick_volume[],
                const long &volume[],
                const int &spread[])
  {
   if(rates_total < gWarmup + 3) return 0;
   if(BarsCalculated(hFast) < rates_total || BarsCalculated(hMid) < rates_total ||
      BarsCalculated(hSlow) < rates_total || BarsCalculated(hATR) < rates_total)
      return 0;                                   // handles not ready yet -> retry next tick

   bool full = (prev_calculated <= 0 || prev_calculated > rates_total);
   int  to_copy = full ? rates_total : rates_total - prev_calculated + 1;

   if(CopyBuffer(hFast, 0, 0, to_copy, BufFast) < to_copy) return 0;
   if(CopyBuffer(hMid,  0, 0, to_copy, BufMid)  < to_copy) return 0;
   if(CopyBuffer(hSlow, 0, 0, to_copy, BufSlow) < to_copy) return 0;
   if(CopyBuffer(hATR,  0, 0, to_copy, BufATR)  < to_copy) return 0;

   int start;
   if(full)
     {
      ArrayInitialize(BufFillA, EMPTY_VALUE);
      ArrayInitialize(BufFillB, EMPTY_VALUE);
      ArrayInitialize(BufBuy, 0.0);
      ArrayInitialize(BufSell, 0.0);
      ArrayInitialize(BufSig, 0.0);
      ArrayInitialize(BufEntry, 0.0);
      ArrayInitialize(BufSL, 0.0);
      ArrayInitialize(BufTP, 0.0);
      ObjectsDeleteAll(0, PFX);
      ResetState();
      DashCreate();
      start = gWarmup;
      if(InpMaxBars > 0 && rates_total - InpMaxBars > start) start = rates_total - InpMaxBars;
     }
   else
      start = prev_calculated - 1;

   //--- per-bar buffers (including the forming bar)
   for(int i = start; i < rates_total; i++)
     {
      if(InpShowEmaZone) { BufFillA[i] = BufFast[i]; BufFillB[i] = BufSlow[i]; }
      if(i >= rates_total - 1 || i > gLastBar)     // never clear a bar the engine already stamped
        { BufBuy[i] = 0.0; BufSell[i] = 0.0; BufSig[i] = 0.0; BufEntry[i] = 0.0; BufSL[i] = 0.0; BufTP[i] = 0.0; }
     }

   //--- closed-bar engine
   int lastClosed = rates_total - 2;
   for(int i = MathMax(start, gLastBar + 1); i <= lastClosed; i++)
     {
      bool live = (!full && i == lastClosed);     // real-time closed bar -> alerts allowed
      ProcessBar(i, live, time, open, high, low, close);
      gLastBar = i;
     }

   DashUpdate(rates_total, time, close);
   return rates_total;
  }

//+------------------------------------------------------------------+
//| Engine: one closed bar                                           |
//+------------------------------------------------------------------+
void ProcessBar(const int i, const bool live,
                const datetime &time[], const double &open[], const double &high[],
                const double &low[], const double &close[])
  {
   if(i < gWarmup) return;
   double f = BufFast[i], m = BufMid[i], s = BufSlow[i];
   if(f == EMPTY_VALUE || m == EMPTY_VALUE || s == EMPTY_VALUE) return;

   //--- 1. alignment memory (previous-direction filter)
   if(f > m && m > s) gLastBullAlign = i;
   if(f < m && m < s) gLastBearAlign = i;

   //--- 2. EMA 9/13 cross
   double fp = BufFast[i - 1], mp = BufMid[i - 1];
   if(f > m && fp <= mp)
     {
      gLastCrossUp = i;
      if(live && InpAlertEmaCross) DoAlert(EVT_XUP, "Bullish EMA crossover (EMA " + IntegerToString(InpEmaFastPeriod) +
                                           " above EMA " + IntegerToString(InpEmaMidPeriod) + ") @ " + Px(close[i]), time[i]);
     }
   if(f < m && fp >= mp)
     {
      gLastCrossDn = i;
      if(live && InpAlertEmaCross) DoAlert(EVT_XDN, "Bearish EMA crossover (EMA " + IntegerToString(InpEmaFastPeriod) +
                                           " below EMA " + IntegerToString(InpEmaMidPeriod) + ") @ " + Px(close[i]), time[i]);
     }

   //--- 3. confirmed pivots (bar P = i - PivotRight)
   int p = i - gPivR;
   if(p - gPivL >= 0)
     {
      if(IsSwingHigh(p, high)) OnSwingHigh(p, i, time, high);
      if(IsSwingLow(p, low))   OnSwingLow(p, i, time, low);
     }

   //--- 4. trendline expiry
   if(gBearTL.active && i - gBearTL.b2 > InpTLMaxAge) TLRetire(gBearTL, i, time, "expired", InpTLKeepReplaced);
   if(gBullTL.active && i - gBullTL.b2 > InpTLMaxAge) TLRetire(gBullTL, i, time, "expired", InpTLKeepReplaced);

   //--- 5. trendline break by CLOSE
   double buf = InpTLBreakPts * _Point;
   if(gBearTL.active)
     {
      double v = TLValue(gBearTL, i);
      if(close[i] > v + buf)
        {
         TLRetire(gBearTL, i, time, "BROKEN (bull breakout)", InpTLKeepBroken);
         bool prevOk = !InpRequirePrevTrend || (gLastBearAlign >= 0 && i - gLastBearAlign <= InpTrendLookback);
         if(prevOk)
           {
            gPend.on = true; gPend.dir = 1; gPend.breakBar = i; gPend.breakTime = time[i];
            gPend.refLow = low[i]; gPend.refHigh = high[i]; gPend.stage = 0; gPend.stageBar = i;
            gPend.touched = false; gPend.retLow = low[i]; gPend.retHigh = high[i];
           }
         else gLastSkipReason = "Bull breakout ignored: no prior bearish trend";
         if(live && InpAlertTLBreak) DoAlert(EVT_BRK_UP, "Bearish trendline BREAKOUT, close " + Px(close[i]) + " above line " + Px(v), time[i]);
        }
     }
   if(gBullTL.active)
     {
      double v = TLValue(gBullTL, i);
      if(close[i] < v - buf)
        {
         TLRetire(gBullTL, i, time, "BROKEN (bear breakdown)", InpTLKeepBroken);
         bool prevOk = !InpRequirePrevTrend || (gLastBullAlign >= 0 && i - gLastBullAlign <= InpTrendLookback);
         if(prevOk)
           {
            gPend.on = true; gPend.dir = -1; gPend.breakBar = i; gPend.breakTime = time[i];
            gPend.refLow = low[i]; gPend.refHigh = high[i]; gPend.stage = 0; gPend.stageBar = i;
            gPend.touched = false; gPend.retLow = low[i]; gPend.retHigh = high[i];
           }
         else gLastSkipReason = "Bear breakdown ignored: no prior bullish trend";
         if(live && InpAlertTLBreak) DoAlert(EVT_BRK_DN, "Bullish trendline BREAKDOWN, close " + Px(close[i]) + " below line " + Px(v), time[i]);
        }
     }

   //--- 6. pending setup -> signal
   EvalPending(i, live, time, open, high, low, close);

   //--- 7. open signals: SL / TP tracking
   TrackTrades(i, live, time, high, low);
  }

//+------------------------------------------------------------------+
//| Pivots                                                           |
//+------------------------------------------------------------------+
bool IsSwingHigh(const int p, const double &high[])
  {
   double h = high[p];
   for(int k = 1; k <= gPivL; k++) if(high[p - k] >= h) return false;
   for(int k = 1; k <= gPivR; k++) if(high[p + k] >= h) return false;
   return true;
  }
bool IsSwingLow(const int p, const double &low[])
  {
   double l = low[p];
   for(int k = 1; k <= gPivL; k++) if(low[p - k] <= l) return false;
   for(int k = 1; k <= gPivR; k++) if(low[p + k] <= l) return false;
   return true;
  }

void PushPivot(Pivot &arr[], const int bar, const datetime t, const double price)
  {
   int n = ArraySize(arr);
   if(n >= 64)
     {
      for(int k = 1; k < n; k++) arr[k - 1] = arr[k];
      n--;
      ArrayResize(arr, n);
     }
   ArrayResize(arr, n + 1);
   arr[n].bar = bar; arr[n].time = t; arr[n].price = price;
  }

// value of the straight line through pivots a and b at bar x (bar-index slope)
double LineAt(const Pivot &a, const Pivot &b, const int x)
  {
   if(b.bar == a.bar) return b.price;
   return b.price + (b.price - a.price) / (double)(b.bar - a.bar) * (double)(x - b.bar);
  }

//--- new confirmed swing high at bar p (confirmed on bar i)
void OnSwingHigh(const int p, const int i, const datetime &time[], const double &high[])
  {
   PushPivot(gSH, p, time[p], high[p]);
   int n = ArraySize(gSH);
   if(n < 2) return;
   Pivot B = gSH[n - 1], prev = gSH[n - 2];

   // a pivot above the active bearish line = wick break -> line no longer valid (no signal)
   if(gBearTL.active && B.price > TLValue(gBearTL, p) + InpTLBreakPts * _Point)
      TLRetire(gBearTL, p, time, "invalidated (wick)", InpTLKeepReplaced);

   if(B.price >= prev.price) return;              // not a lower high

   // start of the run of consecutive lower highs
   int a = n - 2;
   while(a - 1 >= 0 && gSH[a - 1].price > gSH[a].price && B.bar - gSH[a - 1].bar <= InpTLMaxSpan) a--;
   // all intermediate highs must sit on/below the line A->B, else fall back to the last two highs
   bool clean = true;
   for(int k = a + 1; k < n - 1 && clean; k++)
      if(gSH[k].price > LineAt(gSH[a], B, gSH[k].bar) + _Point) clean = false;
   if(!clean || B.bar - gSH[a].bar > InpTLMaxSpan) a = n - 2;
   if(B.bar - gSH[a].bar > InpTLMaxSpan) return;

   if(gBearTL.active) TLRetire(gBearTL, p, time, "replaced", InpTLKeepReplaced);
   TLCreate(gBearTL, gSH[a], B, n - 1 - a + 1, false);
  }

//--- new confirmed swing low at bar p (confirmed on bar i)
void OnSwingLow(const int p, const int i, const datetime &time[], const double &low[])
  {
   PushPivot(gSL, p, time[p], low[p]);
   int n = ArraySize(gSL);
   if(n < 2) return;
   Pivot B = gSL[n - 1], prev = gSL[n - 2];

   if(gBullTL.active && B.price < TLValue(gBullTL, p) - InpTLBreakPts * _Point)
      TLRetire(gBullTL, p, time, "invalidated (wick)", InpTLKeepReplaced);

   if(B.price <= prev.price) return;              // not a higher low

   int a = n - 2;
   while(a - 1 >= 0 && gSL[a - 1].price < gSL[a].price && B.bar - gSL[a - 1].bar <= InpTLMaxSpan) a--;
   bool clean = true;
   for(int k = a + 1; k < n - 1 && clean; k++)
      if(gSL[k].price < LineAt(gSL[a], B, gSL[k].bar) - _Point) clean = false;
   if(!clean || B.bar - gSL[a].bar > InpTLMaxSpan) a = n - 2;
   if(B.bar - gSL[a].bar > InpTLMaxSpan) return;

   if(gBullTL.active) TLRetire(gBullTL, p, time, "replaced", InpTLKeepReplaced);
   TLCreate(gBullTL, gSL[a], B, n - 1 - a + 1, true);
  }

//+------------------------------------------------------------------+
//| Trendlines                                                       |
//+------------------------------------------------------------------+
double TLValue(const TrendLine &tl, const int x)
  {
   if(tl.b2 == tl.b1) return tl.p2;
   return tl.p2 + (tl.p2 - tl.p1) / (double)(tl.b2 - tl.b1) * (double)(x - tl.b2);
  }

void TLCreate(TrendLine &tl, const Pivot &A, const Pivot &B, const int npts, const bool bull)
  {
   tl.exists = true; tl.active = true;
   tl.b1 = A.bar; tl.b2 = B.bar; tl.t1 = A.time; tl.t2 = B.time; tl.p1 = A.price; tl.p2 = B.price;
   tl.npts = npts; tl.endBar = -1;
   tl.name = PFX + (bull ? "BULLTL_" : "BEARTL_") + (string)(long)A.time + "_" + (string)(long)B.time;
   tl.state = "ACTIVE (" + IntegerToString(npts) + " pts)";
   if(!InpShowTrendlines) return;
   if(ObjectFind(0, tl.name) >= 0) ObjectDelete(0, tl.name);   // never duplicate
   if(!ObjectCreate(0, tl.name, OBJ_TREND, 0, tl.t1, tl.p1, tl.t2, tl.p2)) return;
   ObjectSetInteger(0, tl.name, OBJPROP_COLOR, bull ? InpColTLBull : InpColTLBear);
   ObjectSetInteger(0, tl.name, OBJPROP_WIDTH, MathMax(1, InpTLWidth));
   ObjectSetInteger(0, tl.name, OBJPROP_STYLE, InpTLStyle);
   ObjectSetInteger(0, tl.name, OBJPROP_RAY_RIGHT, true);
   ObjectSetInteger(0, tl.name, OBJPROP_BACK, false);
   ObjectSetString(0, tl.name, OBJPROP_TOOLTIP, (bull ? "Bullish trendline (higher lows)" : "Bearish trendline (lower highs)"));
   ObjCommon(tl.name);
  }

// close the line at bar endBar; keep it as history or delete it
void TLRetire(TrendLine &tl, const int endBar, const datetime &time[], const string why, const bool keep)
  {
   tl.active = false; tl.endBar = endBar; tl.state = why;
   if(!InpShowTrendlines || tl.name == "") return;
   if(!keep || ObjectFind(0, tl.name) < 0) { ObjectDelete(0, tl.name); return; }
   ObjectSetInteger(0, tl.name, OBJPROP_RAY_RIGHT, false);
   ObjectSetInteger(0, tl.name, OBJPROP_TIME, 1, time[endBar]);
   ObjectSetDouble(0, tl.name, OBJPROP_PRICE, 1, TLValue(tl, endBar));
   ObjectSetInteger(0, tl.name, OBJPROP_STYLE, STYLE_DASH);
   // FIFO of historical lines
   int n = ArraySize(gTLHist);
   ArrayResize(gTLHist, n + 1);
   gTLHist[n] = tl.name;
   int maxL = MathMax(1, InpTLMaxLines);
   while(ArraySize(gTLHist) > maxL)
     {
      ObjectDelete(0, gTLHist[0]);
      int sz = ArraySize(gTLHist);
      for(int k = 1; k < sz; k++) gTLHist[k - 1] = gTLHist[k];
      ArrayResize(gTLHist, sz - 1);
     }
  }

//+------------------------------------------------------------------+
//| Pending setup evaluation                                         |
//+------------------------------------------------------------------+
void EvalPending(const int i, const bool live,
                 const datetime &time[], const double &open[], const double &high[],
                 const double &low[], const double &close[])
  {
   if(!gPend.on) return;
   int d = gPend.dir;
   double f = BufFast[i], m = BufMid[i], s = BufSlow[i];

   bool aligned  = (d > 0) ? (f > m && m > s) : (f < m && m < s);
   bool emaConf  = (d > 0) ? (f > m) : (f < m);
   bool crossOk  = !InpRequireCross ||
                   ((d > 0) ? (gLastCrossUp >= gPend.breakBar - InpBreakWindow)
                            : (gLastCrossDn >= gPend.breakBar - InpBreakWindow));
   bool aboveEma = (d > 0) ? (close[i] > f && close[i] > m && close[i] > s)
                           : (close[i] < f && close[i] < m && close[i] < s);
   bool candle   = (d > 0) ? (close[i] > open[i]) : (close[i] < open[i]);
   bool needRet  = (InpMode == MODE_CONSERVATIVE || InpEntryMode == ENTRY_RETRACE);

   if(gPend.stage == 0)
     {
      if(i - gPend.breakBar > InpBreakWindow) { gPend.on = false; gLastSkipReason = "Setup expired (no EMA confirmation)"; return; }
      bool ok = false;
      switch(InpMode)
        {
         case MODE_AGGRESSIVE:   ok = crossOk && emaConf; break;
         case MODE_STANDARD:     ok = crossOk && aligned && aboveEma && (needRet || candle); break;
         case MODE_CONSERVATIVE: ok = crossOk && aligned && aboveEma; break;
        }
      if(!ok) return;
      if(needRet)
        {
         gPend.stage = 1; gPend.stageBar = i; gPend.touched = false;
         gPend.retLow = low[i]; gPend.retHigh = high[i];
         return;
        }
      if(FireSignal(d, i, live, time, low, high, close)) gPend.on = false;
      else gPend.on = false;
      return;
     }

   //--- stage 1: EMA retracement entry
   if(i - gPend.stageBar > InpRetraceWindow) { gPend.on = false; gLastSkipReason = "Setup expired (no retracement entry)"; return; }
   if((d > 0 && close[i] < s) || (d < 0 && close[i] > s)) { gPend.on = false; gLastSkipReason = "Setup invalidated (close beyond slow EMA)"; return; }
   double r = (InpRetraceEma == RET_FAST) ? f : m;
   if((d > 0 && low[i] <= r) || (d < 0 && high[i] >= r)) gPend.touched = true;
   gPend.retLow  = MathMin(gPend.retLow, low[i]);
   gPend.retHigh = MathMax(gPend.retHigh, high[i]);
   bool reclaim = (d > 0) ? (close[i] > f) : (close[i] < f);
   if(gPend.touched && candle && reclaim && emaConf)
     {
      FireSignal(d, i, live, time, low, high, close);
      gPend.on = false;
     }
  }

//+------------------------------------------------------------------+
//| Signal creation                                                  |
//+------------------------------------------------------------------+
bool FireSignal(const int d, const int i, const bool live,
                const datetime &time[], const double &low[], const double &high[], const double &close[])
  {
   double entry = close[i];                       // confirmed close of the signal bar

   double sl = 0.0, bufp = InpSLBufferPts * _Point;
   switch(InpSLMode)
     {
      case SL_CANDLE:
        {
         if(d > 0)
           {
            double ref = MathMin(gPend.refLow, low[i]);
            if(gPend.stage == 1) ref = MathMin(ref, gPend.retLow);
            sl = ref - bufp;
           }
         else
           {
            double ref = MathMax(gPend.refHigh, high[i]);
            if(gPend.stage == 1) ref = MathMax(ref, gPend.retHigh);
            sl = ref + bufp;
           }
         break;
        }
      case SL_ATR:
        {
         double atr = BufATR[i];
         if(atr <= 0.0 || atr == EMPTY_VALUE) { gLastSkipReason = "Signal skipped: ATR not ready"; return false; }
         sl = (d > 0) ? entry - atr * InpATRMult - bufp : entry + atr * InpATRMult + bufp;
         break;
        }
      case SL_FIXED:
         sl = (d > 0) ? entry - InpFixedSLPts * _Point - bufp : entry + InpFixedSLPts * _Point + bufp;
         break;
     }
   double dist = (d > 0) ? entry - sl : sl - entry;
   if(dist <= 0.0 || dist < InpMinSLPts * _Point)
     {
      gLastSkipReason = (d > 0 ? "BUY" : "SELL") + " skipped: SL distance " + Px(dist) + " < minimum";
      return false;
     }
   double tp = (d > 0) ? entry + dist * InpRR : entry - dist * InpRR;
   entry = NormalizeDouble(entry, _Digits);
   sl    = NormalizeDouble(sl, _Digits);
   tp    = NormalizeDouble(tp, _Digits);

   //--- record
   int n = ArraySize(gSig);
   ArrayResize(gSig, n + 1);
   gSig[n].bar = i; gSig[n].time = time[i]; gSig[n].dir = d;
   gSig[n].entry = entry; gSig[n].sl = sl; gSig[n].tp = tp; gSig[n].status = 0;
   gSig[n].tag = (d > 0 ? "B_" : "S_") + (string)(long)time[i];
   gSig[n].drawn = false;

   //--- data-window buffers (always, even when hidden)
   BufSig[i] = d; BufEntry[i] = entry; BufSL[i] = sl; BufTP[i] = tp;

   //--- visuals
   bool draw = InpShowHistorical || live;
   if(draw)
     {
      if(InpLatestOnly)
         for(int k = 0; k < n; k++) EraseSignal(k);
      DrawSignal(n, low, high);
     }
   TrimSignals();

   if(live && InpAlertSignals)
      DoAlert(d > 0 ? EVT_BUY : EVT_SELL,
              (d > 0 ? "BUY" : "SELL") + " signal | Entry " + Px(entry) + " SL " + Px(sl) + " TP " + Px(tp) +
              " RR 1:" + DoubleToString(InpRR, 2) + " | " + ModeName(), time[i]);
   gLastSkipReason = "";
   return true;
  }

string ModeName()
  {
   switch(InpMode)
     {
      case MODE_AGGRESSIVE:   return "Aggressive";
      case MODE_CONSERVATIVE: return "Conservative";
     }
   return "Standard";
  }

void DrawSignal(const int k, const double &low[], const double &high[])
  {
   int i = gSig[k].bar, d = gSig[k].dir;
   string tag = gSig[k].tag;
   gSig[k].drawn = true;
   if(d > 0) BufBuy[i] = low[i]; else BufSell[i] = high[i];

   double atr = BufATR[i];
   if(atr <= 0.0 || atr == EMPTY_VALUE) atr = 20 * _Point;
   double off1 = atr * 0.8, off2 = atr * 1.6;

   if(InpShowLabels)
     {
      string nm = PFX + "LBL_" + tag;
      double py = (d > 0) ? low[i] - off1 : high[i] + off1;
      if(ObjectCreate(0, nm, OBJ_TEXT, 0, gSig[k].time, py))
        {
         ObjectSetString(0, nm, OBJPROP_TEXT, d > 0 ? "BUY" : "SELL");
         ObjectSetInteger(0, nm, OBJPROP_COLOR, d > 0 ? InpColLabelBuy : InpColLabelSell);
         ObjectSetInteger(0, nm, OBJPROP_FONTSIZE, MathMax(6, InpLabelFont + 1));
         ObjectSetString(0, nm, OBJPROP_FONT, "Arial Bold");
         ObjectSetInteger(0, nm, OBJPROP_ANCHOR, d > 0 ? ANCHOR_UPPER : ANCHOR_LOWER);
         ObjCommon(nm);
        }
      if(InpShowSignalInfo)
        {
         string ni = PFX + "INF_" + tag;
         double py2 = (d > 0) ? low[i] - off2 : high[i] + off2;
         if(ObjectCreate(0, ni, OBJ_TEXT, 0, gSig[k].time, py2))
           {
            ObjectSetString(0, ni, OBJPROP_TEXT, "E " + Px(gSig[k].entry) + "  SL " + Px(gSig[k].sl) +
                            "  TP " + Px(gSig[k].tp) + "  RR 1:" + DoubleToString(InpRR, 2));
            ObjectSetInteger(0, ni, OBJPROP_COLOR, d > 0 ? InpColLabelBuy : InpColLabelSell);
            ObjectSetInteger(0, ni, OBJPROP_FONTSIZE, MathMax(6, InpLabelFont));
            ObjectSetString(0, ni, OBJPROP_FONT, "Arial");
            ObjectSetInteger(0, ni, OBJPROP_ANCHOR, d > 0 ? ANCHOR_UPPER : ANCHOR_LOWER);
            ObjCommon(ni);
           }
        }
     }

   datetime t2 = gSig[k].time + (datetime)(MathMax(2, InpLevelLen) * PeriodSeconds());
   if(InpShowEntryLine) LevelLine(PFX + "ENT_" + tag, gSig[k].time, t2, gSig[k].entry, InpColEntry, "Entry " + Px(gSig[k].entry));
   if(InpShowSLLine)    LevelLine(PFX + "SL_"  + tag, gSig[k].time, t2, gSig[k].sl,    InpColSL,    "SL " + Px(gSig[k].sl));
   if(InpShowTPLine)    LevelLine(PFX + "TP_"  + tag, gSig[k].time, t2, gSig[k].tp,    InpColTP,    "TP " + Px(gSig[k].tp));
  }

void LevelLine(const string nm, const datetime t1, const datetime t2, const double price, const color col, const string txt)
  {
   if(!ObjectCreate(0, nm, OBJ_TREND, 0, t1, price, t2, price)) return;
   ObjectSetInteger(0, nm, OBJPROP_COLOR, col);
   ObjectSetInteger(0, nm, OBJPROP_WIDTH, MathMax(1, InpLevelWidth));
   ObjectSetInteger(0, nm, OBJPROP_STYLE, InpLevelStyle);
   ObjectSetInteger(0, nm, OBJPROP_RAY_RIGHT, false);
   ObjectSetInteger(0, nm, OBJPROP_BACK, false);
   ObjectSetString(0, nm, OBJPROP_TEXT, txt);
   ObjectSetString(0, nm, OBJPROP_TOOLTIP, txt);
   ObjCommon(nm);
  }

void EraseSignal(const int k)
  {
   if(k < 0 || k >= ArraySize(gSig)) return;
   string tag = gSig[k].tag;
   ObjectDelete(0, PFX + "LBL_" + tag);
   ObjectDelete(0, PFX + "INF_" + tag);
   ObjectDelete(0, PFX + "ENT_" + tag);
   ObjectDelete(0, PFX + "SL_"  + tag);
   ObjectDelete(0, PFX + "TP_"  + tag);
   int i = gSig[k].bar;
   if(i >= 0 && i < ArraySize(BufBuy)) { BufBuy[i] = 0.0; BufSell[i] = 0.0; }
   gSig[k].drawn = false;
  }

void TrimSignals()
  {
   int maxS = MathMax(1, InpMaxSignals);
   while(ArraySize(gSig) > maxS)
     {
      EraseSignal(0);
      int n = ArraySize(gSig);
      for(int k = 1; k < n; k++) gSig[k - 1] = gSig[k];
      ArrayResize(gSig, n - 1);
     }
  }

//+------------------------------------------------------------------+
//| Open signal tracking (SL / TP hit on closed bars)                |
//+------------------------------------------------------------------+
void TrackTrades(const int i, const bool live, const datetime &time[], const double &high[], const double &low[])
  {
   int n = ArraySize(gSig);
   for(int k = 0; k < n; k++)
     {
      if(gSig[k].status != 0 || gSig[k].bar >= i) continue;
      int d = gSig[k].dir;
      bool slHit = (d > 0) ? (low[i] <= gSig[k].sl) : (high[i] >= gSig[k].sl);
      bool tpHit = (d > 0) ? (high[i] >= gSig[k].tp) : (low[i] <= gSig[k].tp);
      if(!slHit && !tpHit) continue;
      gSig[k].status = slHit ? 2 : 1;            // SL first when both touched inside one bar (conservative)
      string nm = PFX + "LBL_" + gSig[k].tag;
      if(gSig[k].drawn && ObjectFind(0, nm) >= 0)
         ObjectSetString(0, nm, OBJPROP_TEXT, (d > 0 ? "BUY " : "SELL ") + (slHit ? "[SL]" : "[TP]"));
      if(live && InpAlertSLTP)
         DoAlert(slHit ? EVT_SL : EVT_TP,
                 (d > 0 ? "BUY" : "SELL") + " signal of " + TimeToString(gSig[k].time, TIME_DATE | TIME_MINUTES) +
                 (slHit ? " -> STOP LOSS hit @ " + Px(gSig[k].sl) : " -> TAKE PROFIT hit @ " + Px(gSig[k].tp)), time[i]);
     }
  }

//+------------------------------------------------------------------+
//| Dashboard                                                        |
//+------------------------------------------------------------------+
string DashName(const int row, const bool val) { return PFX + "DASH_" + (val ? "V" : "L") + IntegerToString(row); }

void DashCreate()
  {
   if(!InpShowDash) return;
   string bg = PFX + "DASH_BG";
   int w = MathMax(120, InpDashWidth), rh = MathMax(10, InpDashRowH);
   int h = rh * DASH_ROWS + 10;
   if(ObjectFind(0, bg) < 0) ObjectCreate(0, bg, OBJ_RECTANGLE_LABEL, 0, 0, 0);
   ObjectSetInteger(0, bg, OBJPROP_CORNER, InpDashCorner);
   ObjectSetInteger(0, bg, OBJPROP_XDISTANCE, InpDashX);
   ObjectSetInteger(0, bg, OBJPROP_YDISTANCE, InpDashY);
   ObjectSetInteger(0, bg, OBJPROP_XSIZE, w);
   ObjectSetInteger(0, bg, OBJPROP_YSIZE, h);
   ObjectSetInteger(0, bg, OBJPROP_BGCOLOR, InpColDashBg);
   ObjectSetInteger(0, bg, OBJPROP_COLOR, InpColDashBorder);
   ObjectSetInteger(0, bg, OBJPROP_BORDER_TYPE, BORDER_FLAT);
   ObjectSetInteger(0, bg, OBJPROP_BACK, false);
   ObjCommon(bg);

   bool right = (InpDashCorner == CORNER_RIGHT_UPPER || InpDashCorner == CORNER_RIGHT_LOWER);
   bool lower = (InpDashCorner == CORNER_LEFT_LOWER || InpDashCorner == CORNER_RIGHT_LOWER);
   ENUM_ANCHOR_POINT anc = right ? (lower ? ANCHOR_RIGHT_LOWER : ANCHOR_RIGHT_UPPER)
                                 : (lower ? ANCHOR_LEFT_LOWER : ANCHOR_LEFT_UPPER);
   for(int r = 0; r < DASH_ROWS; r++)
     {
      for(int v = 0; v < 2; v++)
        {
         string nm = DashName(r, v == 1);
         if(ObjectFind(0, nm) < 0) ObjectCreate(0, nm, OBJ_LABEL, 0, 0, 0);
         ObjectSetInteger(0, nm, OBJPROP_CORNER, InpDashCorner);
         int x = InpDashX + 6 + (v == 1 ? (int)(w * 0.42) : 0);
         if(right) x = InpDashX + w - 6 - (v == 1 ? 0 : (int)(w * 0.58));
         int y = InpDashY + 5 + r * rh;
         if(lower) y = InpDashY + h - 5 - (r + 1) * rh;
         ObjectSetInteger(0, nm, OBJPROP_XDISTANCE, x);
         ObjectSetInteger(0, nm, OBJPROP_YDISTANCE, y);
         ObjectSetInteger(0, nm, OBJPROP_ANCHOR, anc);
         ObjectSetInteger(0, nm, OBJPROP_FONTSIZE, MathMax(6, InpDashFont));
         ObjectSetString(0, nm, OBJPROP_FONT, InpDashFontName);
         ObjectSetInteger(0, nm, OBJPROP_COLOR, InpColDashText);
         ObjectSetString(0, nm, OBJPROP_TEXT, "");
         ObjectSetInteger(0, nm, OBJPROP_BACK, false);
         ObjCommon(nm);
        }
     }
  }

void DashRow(const int r, const string label, const string value, const color col)
  {
   string nl = DashName(r, false), nv = DashName(r, true);
   ObjectSetString(0, nl, OBJPROP_TEXT, label);
   ObjectSetString(0, nv, OBJPROP_TEXT, value);
   ObjectSetInteger(0, nv, OBJPROP_COLOR, col);
  }

void DashUpdate(const int rates_total, const datetime &time[], const double &close[])
  {
   if(!InpShowDash) return;
   int cur = rates_total - 1, cl = rates_total - 2;
   double f = BufFast[cur], m = BufMid[cur], s = BufSlow[cur];
   int align = (f > m && m > s) ? 1 : ((f < m && m < s) ? -1 : 0);
   int alignC = (BufFast[cl] > BufMid[cl] && BufMid[cl] > BufSlow[cl]) ? 1 :
                ((BufFast[cl] < BufMid[cl] && BufMid[cl] < BufSlow[cl]) ? -1 : 0);
   color cT = InpColDashText;
   string trend = "RANGING";
   color cTrend = cT;
   if(alignC > 0) { trend = "BULLISH"; cTrend = InpColDashBull; }
   else if(alignC < 0) { trend = "BEARISH"; cTrend = InpColDashBear; }
   else if(close[cl] > BufSlow[cl]) { trend = "RANGING (above EMA " + IntegerToString(InpEmaSlowPeriod) + ")"; }
   else trend = "RANGING (below EMA " + IntegerToString(InpEmaSlowPeriod) + ")";

   string alTxt = "Mixed"; color cAl = cT;
   string nf = IntegerToString(InpEmaFastPeriod), nmid = IntegerToString(InpEmaMidPeriod), ns = IntegerToString(InpEmaSlowPeriod);
   if(align > 0) { alTxt = nf + " > " + nmid + " > " + ns; cAl = InpColDashBull; }
   else if(align < 0) { alTxt = nf + " < " + nmid + " < " + ns; cAl = InpColDashBear; }

   int r = 0;
   DashRow(r++, "TEMA TL-EMA PRO", "v1.00  " + ModeName(), cT);
   DashRow(r++, "Symbol", _Symbol, cT);
   DashRow(r++, "Timeframe", TfName() + "  (" + TimeToString(time[cur], TIME_MINUTES) + ")", cT);
   DashRow(r++, "Market Trend", trend, cTrend);
   DashRow(r++, "EMA " + nf, Px(f), InpColEmaFast == clrWhite ? cT : InpColEmaFast);
   DashRow(r++, "EMA " + nmid, Px(m), InpColEmaMid == clrWhite ? cT : InpColEmaMid);
   DashRow(r++, "EMA " + ns, Px(s), InpColEmaSlow == clrWhite ? cT : InpColEmaSlow);
   DashRow(r++, "EMA Alignment", alTxt, cAl);
   DashRow(r++, "Bear Trendline", gBearTL.exists ? gBearTL.state : "none", gBearTL.active ? InpColDashBear : cT);
   DashRow(r++, "Bull Trendline", gBullTL.exists ? gBullTL.state : "none", gBullTL.active ? InpColDashBull : cT);

   string pend = "-";
   color cPend = cT;
   if(gPend.on)
     {
      pend = (gPend.dir > 0 ? "BUY setup: " : "SELL setup: ") + (gPend.stage == 0 ? "await EMA confirm" : "await retrace entry");
      cPend = gPend.dir > 0 ? InpColDashBull : InpColDashBear;
     }
   else if(gLastSkipReason != "") pend = gLastSkipReason;
   DashRow(r++, "Setup", pend, cPend);

   int n = ArraySize(gSig);
   if(n > 0)
     {
      Signal sg = gSig[n - 1];
      color cS = sg.dir > 0 ? InpColDashBull : InpColDashBear;
      string st = (sg.status == 0) ? "OPEN" : (sg.status == 1 ? "TP HIT" : "SL HIT");
      DashRow(r++, "Latest Signal", (sg.dir > 0 ? "BUY  " : "SELL ") + TimeToString(sg.time, TIME_DATE | TIME_MINUTES), cS);
      DashRow(r++, "Entry Price", Px(sg.entry), InpColEntry == clrWhite ? cT : InpColEntry);
      DashRow(r++, "Stop Loss", Px(sg.sl) + "  (" + DoubleToString(MathAbs(sg.entry - sg.sl) / _Point, 0) + " pts)", InpColSL);
      DashRow(r++, "Take Profit", Px(sg.tp) + "  (" + DoubleToString(MathAbs(sg.tp - sg.entry) / _Point, 0) + " pts)", InpColTP);
      DashRow(r++, "Risk Reward", "1 : " + DoubleToString(InpRR, 2), cT);
      DashRow(r++, "Signal Status", st, sg.status == 1 ? InpColDashBull : (sg.status == 2 ? InpColDashBear : cT));
     }
   else
     {
      DashRow(r++, "Latest Signal", "none yet", cT);
      DashRow(r++, "Entry Price", "-", cT);
      DashRow(r++, "Stop Loss", "-", cT);
      DashRow(r++, "Take Profit", "-", cT);
      DashRow(r++, "Risk Reward", "1 : " + DoubleToString(InpRR, 2), cT);
      DashRow(r++, "Signal Status", "-", cT);
     }
   DashRow(r++, "Signals / Pivots", IntegerToString(n) + " / " + IntegerToString(ArraySize(gSH) + ArraySize(gSL)), cT);
  }
//+------------------------------------------------------------------+
