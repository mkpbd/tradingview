// Exports M1 bars of several symbols to Common/Files/bars_<SYM>_M1.csv (run in Strategy Tester)
#property strict
input string InpSyms = "XAUUSD,BTCUSD,USTEC,EURUSD";
input datetime InpFrom = D'2026.09.15 00:00';
string g_syms[];
bool g_done[];
int OnInit()
  {
   int n = StringSplit(InpSyms, ',', g_syms);
   ArrayResize(g_done, n);
   for(int i = 0; i < n; i++) { g_done[i] = false; SymbolSelect(g_syms[i], true); }
   return INIT_SUCCEEDED;
  }
void OnTick()
  {
   bool all = true;
   for(int i = 0; i < ArraySize(g_syms); i++)
     {
      if(g_done[i]) continue;
      MqlRates r[];
      int got = CopyRates(g_syms[i], PERIOD_M1, InpFrom, TimeCurrent(), r);
      if(got <= 0) { all = false; continue; }
      int h = FileOpen("bars_" + g_syms[i] + "_M1.csv", FILE_WRITE | FILE_ANSI | FILE_COMMON | FILE_TXT);
      if(h == INVALID_HANDLE) { all = false; continue; }
      for(int k = 0; k < got; k++)
         FileWriteString(h, StringFormat("%I64d,%.5f,%.5f,%.5f,%.5f\n", (long)r[k].time, r[k].open, r[k].high, r[k].low, r[k].close));
      FileClose(h);
      PrintFormat("exported %s %d bars %s .. %s", g_syms[i], got, TimeToString(r[0].time), TimeToString(r[got - 1].time));
      g_done[i] = true;
     }
   if(all) TesterStop();
  }
