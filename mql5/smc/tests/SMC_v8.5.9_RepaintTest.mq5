//+------------------------------------------------------------------+
//|                                     SMC_v8.5.9_RepaintTest.mq5   |
//|  Strategy Tester check for SMC_v8.5.9_MT5 (non-repaint + live vs |
//|  history consistency).                                           |
//|  1. Handle A is created at the start and read on EVERY new bar,  |
//|     so the indicator runs its incremental (real-time) path.      |
//|  2. At the end a second handle B (different font input = a new  |
//|     instance) recalculates the whole history in one pass.        |
//|  3. All 20 data-window buffers of A and B are compared bar by    |
//|     bar. Any difference = repaint / history-vs-live mismatch.    |
//|  Usage: put SMC_v8.5.9_MT5.ex5 in MQL5/Indicators/SMC/, run this |
//|  EA in the Strategy Tester (any symbol / TF, "Open prices only"  |
//|  or "Every tick"), read the Journal.                              |
//+------------------------------------------------------------------+
#property version "1.00"

#define IND "SMC\\SMC_v8.5.9_MT5"
#define NB  20

int      hA = INVALID_HANDLE;
datetime lastBar = 0;
int      nSig = 0, nEvt = 0;

int OnInit()
{
   // inputs in declaration order: group "0 · MT5 port" (counts as a parameter), i_calcBars, i_srvGmt, i_font, i_alertPopup
   // calcBars is large so both instances start at the same first bar
   hA = iCustom(_Symbol, _Period, IND, "", 1000000, -99, "Arial", false);
   if(hA == INVALID_HANDLE) { Print("iCustom A failed ", GetLastError()); return INIT_FAILED; }
   return INIT_SUCCEEDED;
}

void OnTick()
{
   datetime t = iTime(_Symbol, _Period, 0);
   if(t == lastBar) return;
   lastBar = t;
   double v[1];
   // force the calculation on every new bar; count ICT+ signals / events of the bar that just closed
   if(CopyBuffer(hA, 14, 1, 1, v) == 1 && v[0] != EMPTY_VALUE) nSig++;
   if(CopyBuffer(hA, 15, 1, 1, v) == 1 && v[0] != EMPTY_VALUE) nEvt++;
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
   int hB = iCustom(_Symbol, _Period, IND, "", 1000000, -99, "Tahoma", false);
   if(hB == INVALID_HANDLE) { Print("iCustom B failed ", GetLastError()); return; }
   int n = Bars(_Symbol, _Period);
   double a[], b[];
   // wait for B to finish its full pass
   for(int k = 0; k < 200 && BarsCalculated(hB) < n; k++) Sleep(50);
   int bad = 0, cmp = 0;
   string first = "";
   for(int buf = 0; buf < NB; buf++)
   {
      int ca = CopyBuffer(hA, buf, 1, n - 1, a);      // closed bars only (shift 1 = last closed)
      int cb = CopyBuffer(hB, buf, 1, n - 1, b);
      int m = MathMin(ca, cb);
      if(m <= 0) { PrintFormat("buffer %d: copy failed A=%d B=%d err=%d", buf, ca, cb, GetLastError()); continue; }
      for(int i = 0; i < m; i++)
      {
         cmp++;
         if(!Same(a[i], b[i]))
         {
            bad++;
            if(first == "") first = StringFormat("buffer %d bar %d (from oldest): live=%.6f history=%.6f", buf, i, a[i], b[i]);
         }
      }
   }
   PrintFormat("SMC v8.5.9 repaint test: %d values compared, %d mismatches. ICT+ signal bars=%d, event bars=%d (live pass).",
               cmp, bad, nSig, nEvt);
   if(bad > 0) Print("first mismatch: ", first);
   else Print("PASS: live (bar-by-bar) and full-history results are identical for all ", NB, " buffers (VWAP band is off by default: 18 / 19 are empty).");
   IndicatorRelease(hB);
   IndicatorRelease(hA);
}
