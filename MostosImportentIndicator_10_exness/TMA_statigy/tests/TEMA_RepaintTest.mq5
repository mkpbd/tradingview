//+------------------------------------------------------------------+
//|                                             TEMA_RepaintTest.mq5 |
//|  Strategy Tester check for TEMA_Trendline_EMA_Pro:               |
//|  non-repaint + live-vs-history consistency.                      |
//|  1. Handle A is created at the start and read on EVERY new bar,  |
//|     so the indicator runs its incremental (real-time) path.      |
//|  2. At the end a second handle B (different EMA width input =    |
//|     a new instance) recalculates the whole history in one pass.  |
//|  3. Buffers 0..10 (EMA x3, zone x2, BUY, SELL, signal, entry,    |
//|     SL, TP) of A and B are compared bar by bar. Any difference   |
//|     = repaint / history-vs-live mismatch.                        |
//|  Usage: TEMA_Trendline_EMA_Pro.ex5 in MQL5/Indicators/TEMA/,     |
//|  run this EA in the Strategy Tester, read the Journal.           |
//+------------------------------------------------------------------+
#property version "1.00"

#define IND "TEMA\\TEMA_Trendline_EMA_Pro"
#define NB  11

input int TMode = 1;        // 0 Aggressive, 1 Standard, 2 Conservative
input int TEntry = 0;       // 0 close, 1 EMA retrace (only reached via full param list)

int      hA = INVALID_HANDLE;
datetime lastBar = 0;
int      nBuy = 0, nSell = 0;

// inputs in declaration order; "input group" lines count as (string) parameters
int MakeHandle(const int width)
{
   return iCustom(_Symbol, _Period, IND,
                  "",            // group 1
                  TMode,         // InpMode
                  0,             // InpMaxBars (all history, same start for both instances)
                  true,          // InpRequirePrevTrend
                  30,            // InpTrendLookback
                  "",            // group 2
                  9, 13, 21,     // EMA periods
                  PRICE_CLOSE,   // InpEmaPrice
                  true, true, true, // show EMAs
                  width);        // InpEmaWidth (visual only -> distinct instance)
}

int OnInit()
{
   hA = MakeHandle(1);
   if(hA == INVALID_HANDLE) { Print("iCustom A failed ", GetLastError()); return INIT_FAILED; }
   return INIT_SUCCEEDED;
}

void OnTick()
{
   datetime t = iTime(_Symbol, _Period, 0);
   if(t == lastBar) return;
   lastBar = t;
   double v[1];
   // force the calculation on every new bar; count signals of the bar that just closed
   if(CopyBuffer(hA, 7, 1, 1, v) == 1)
   {
      if(v[0] > 0.5) nBuy++;
      if(v[0] < -0.5) nSell++;
   }
}

bool Same(const double a, const double b)
{
   bool ea = a == EMPTY_VALUE || !MathIsValidNumber(a), eb = b == EMPTY_VALUE || !MathIsValidNumber(b);
   if(ea || eb) return ea == eb;
   return MathAbs(a - b) <= 1e-8 * MathMax(1.0, MathAbs(a));
}

void OnDeinit(const int reason)
{
   if(hA == INVALID_HANDLE) return;
   int hB = MakeHandle(2);
   if(hB == INVALID_HANDLE) { Print("iCustom B failed ", GetLastError()); return; }
   int n = Bars(_Symbol, _Period);
   double a[], b[];
   for(int k = 0; k < 200 && BarsCalculated(hB) < n; k++) Sleep(50);
   int bad = 0, cmp = 0, sigA = 0, sigB = 0;
   string first = "";
   for(int buf = 0; buf < NB; buf++)
   {
      int ca = CopyBuffer(hA, buf, 1, n - 1, a);      // closed bars only
      int cb = CopyBuffer(hB, buf, 1, n - 1, b);
      int m = MathMin(ca, cb);
      if(m <= 0) { PrintFormat("buffer %d: copy failed A=%d B=%d err=%d", buf, ca, cb, GetLastError()); continue; }
      for(int i = 0; i < m; i++)
      {
         cmp++;
         if(buf == 7) { if(a[i] != 0.0) sigA++; if(b[i] != 0.0) sigB++; }
         if(!Same(a[i], b[i]))
         {
            bad++;
            if(first == "") first = StringFormat("buffer %d bar %d (from oldest): live=%.6f history=%.6f", buf, i, a[i], b[i]);
         }
      }
   }
   PrintFormat("TEMA repaint test (mode %d): %d values compared, %d mismatches. Live pass: BUY=%d SELL=%d. Signal bars live=%d history=%d.",
               TMode, cmp, bad, nBuy, nSell, sigA, sigB);
   if(bad > 0) Print("first mismatch: ", first);
   else Print("PASS: live (bar-by-bar) and full-history results are identical for all 11 buffers.");
   Outcome(hA, n);
   IndicatorRelease(hB);
   IndicatorRelease(hA);
}

//--- walk forward from every signal bar: first touch of TP or SL (SL wins a tie bar) -> win rate per side
void Outcome(const int h, const int n)
{
   double sig[], en[], sl[], tp[], hi[], lo[], tm[];
   datetime t[];
   if(CopyBuffer(h, 7, 0, n, sig) != n || CopyBuffer(h, 8, 0, n, en) != n ||
      CopyBuffer(h, 9, 0, n, sl) != n || CopyBuffer(h, 10, 0, n, tp) != n) { Print("outcome: copy failed"); return; }
   if(CopyHigh(_Symbol, _Period, 0, n, hi) != n || CopyLow(_Symbol, _Period, 0, n, lo) != n ||
      CopyTime(_Symbol, _Period, 0, n, t) != n) { Print("outcome: price copy failed"); return; }
   ArraySetAsSeries(sig, false); ArraySetAsSeries(en, false); ArraySetAsSeries(sl, false); ArraySetAsSeries(tp, false);
   ArraySetAsSeries(hi, false); ArraySetAsSeries(lo, false); ArraySetAsSeries(t, false);
   int wB = 0, lB = 0, wS = 0, lS = 0, open = 0, tot = 0;
   double sumSL = 0, sumBars = 0;
   datetime first = 0, last = 0;
   for(int i = 0; i < n - 1; i++)
   {
      if(sig[i] == 0.0) continue;
      int d = (sig[i] > 0) ? 1 : -1;
      tot++; if(first == 0) first = t[i]; last = t[i];
      sumSL += MathAbs(en[i] - sl[i]) / _Point;
      int res = 0, k;
      for(k = i + 1; k < n; k++)
      {
         bool slHit = (d > 0) ? lo[k] <= sl[i] : hi[k] >= sl[i];
         bool tpHit = (d > 0) ? hi[k] >= tp[i] : lo[k] <= tp[i];
         if(slHit) { res = -1; break; }
         if(tpHit) { res = 1; break; }
      }
      if(res == 0) { open++; continue; }
      sumBars += (k - i);
      if(d > 0) { if(res > 0) wB++; else lB++; } else { if(res > 0) wS++; else lS++; }
   }
   int closed = wB + lB + wS + lS;
   double wr = closed > 0 ? 100.0 * (wB + wS) / closed : 0.0;
   PrintFormat("TEMA outcome (mode %d, %s %s, %s..%s): signals=%d  BUY %d W / %d L  SELL %d W / %d L  open=%d  winrate=%.1f%%  avg SL=%.0f pts  avg bars to exit=%.1f",
               TMode, _Symbol, EnumToString(_Period), TimeToString(first, TIME_DATE), TimeToString(last, TIME_DATE),
               tot, wB, lB, wS, lS, open, wr, tot > 0 ? sumSL / tot : 0.0, closed > 0 ? sumBars / closed : 0.0);
}
