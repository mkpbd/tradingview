//+------------------------------------------------------------------+
//|                                          SMC_v8.5.7_Snap.mq5     |
//|  Chart check for SMC_v8.5.7_MT5.                                 |
//|  Drop on any chart: attaches SMC v8.5.7 (default inputs) if it   |
//|  is not on the chart yet, waits for the calculation, then writes |
//|    MQL5/Files/SMC857_snap.png  (chart screenshot)                |
//|    MQL5/Files/SMC857_snap.txt  (ICT+ counts + last events)       |
//+------------------------------------------------------------------+
#property version "1.00"
#property script_show_inputs

#define IND   "SMC\\SMC_v8.5.7_MT5"
#define SNAME "SMC Suite v8.5.7"
#define PFX   "SMC857_"

input int  i_w      = 1600;   // Screenshot width
input int  i_h      = 900;    // Screenshot height
input int  i_events = 15;     // Last ICT+ events to list

string Bits(const int b)
{
   string s = "";
   if((b & 1) != 0)  s += "RB+ ";
   if((b & 2) != 0)  s += "RB- ";
   if((b & 4) != 0)  s += "hCHoCH+ ";
   if((b & 8) != 0)  s += "hCHoCH- ";
   if((b & 16) != 0) s += "CISD+ ";
   if((b & 32) != 0) s += "CISD- ";
   return s;
}

void OnStart()
{
   int h = ChartIndicatorGet(0, 0, SNAME);
   bool added = false;
   if(h == INVALID_HANDLE)
   {
      h = iCustom(_Symbol, _Period, IND);
      if(h == INVALID_HANDLE) { Print("iCustom failed ", GetLastError(), " (is ", IND, ".ex5 in MQL5/Indicators?)"); return; }
      if(!ChartIndicatorAdd(0, 0, h)) { Print("ChartIndicatorAdd failed ", GetLastError()); return; }
      added = true;
   }
   int n = Bars(_Symbol, _Period);
   for(int k = 0; k < 600 && BarsCalculated(h) < n; k++) Sleep(100);
   Sleep(1500);
   ChartRedraw();
   Sleep(500);

   double sg[], ev[];
   datetime tm[];
   int cs = CopyBuffer(h, 14, 0, n, sg);
   int ce = CopyBuffer(h, 15, 0, n, ev);
   CopyTime(_Symbol, _Period, 0, n, tm);
   int m = MathMin(MathMin(cs, ce), ArraySize(tm));
   int nb = 0, ns = 0, nc = 0, k6[6] = {0, 0, 0, 0, 0, 0};
   string last = "";
   int shown = 0;
   for(int i = m - 1; i >= 0; i--)
   {
      bool hs = sg[i] != EMPTY_VALUE, he = ev[i] != EMPTY_VALUE;
      if(hs) { if(sg[i] > 0) nb++; else ns++; if(MathAbs(sg[i]) >= 2) nc++; }
      if(he) { int b = (int)ev[i]; for(int j = 0; j < 6; j++) if((b & (1 << j)) != 0) k6[j]++; }
      if((hs || he) && shown < i_events)
      {
         last += StringFormat("  %s  event=%s signal=%s\n", TimeToString(tm[i]),
                              he ? Bits((int)ev[i]) : "-",
                              hs ? (sg[i] > 0 ? (sg[i] >= 2 ? "BUY (confluence)" : "BUY") : (sg[i] <= -2 ? "SELL (confluence)" : "SELL")) : "-");
         shown++;
      }
   }
   int obj = 0, oRect = 0, oText = 0, oEdit = 0, oTrend = 0;
   for(int i = ObjectsTotal(0, -1, -1) - 1; i >= 0; i--)
   {
      string nm = ObjectName(0, i, -1, -1);
      if(StringFind(nm, PFX) != 0) continue;
      obj++;
      long t = ObjectGetInteger(0, nm, OBJPROP_TYPE);
      if(t == OBJ_RECTANGLE) oRect++;
      else if(t == OBJ_TEXT) oText++;
      else if(t == OBJ_EDIT) oEdit++;
      else if(t == OBJ_TREND) oTrend++;
   }
   string rep = StringFormat("SMC v8.5.7 snap  %s %s  bars=%d calculated=%d  attached_now=%s\n",
                             _Symbol, EnumToString(_Period), n, BarsCalculated(h), added ? "yes" : "no");
   rep += StringFormat("ICT+ signals: BUY=%d SELL=%d (confluence %d)\n", nb, ns, nc);
   rep += StringFormat("ICT+ events : RB+=%d RB-=%d hCHoCH+=%d hCHoCH-=%d CISD+=%d CISD-=%d\n", k6[0], k6[1], k6[2], k6[3], k6[4], k6[5]);
   rep += StringFormat("Objects %s*: %d (rect %d, text %d, label %d, line %d)\n", PFX, obj, oRect, oText, oEdit, oTrend);
   rep += "Last ICT+ bars (newest first):\n" + last;

   bool shot = ChartScreenShot(0, "SMC857_snap.png", i_w, i_h, ALIGN_RIGHT);
   int f = FileOpen("SMC857_snap.txt", FILE_WRITE | FILE_TXT | FILE_ANSI);
   if(f != INVALID_HANDLE) { FileWriteString(f, rep); FileClose(f); }
   Print(rep);
   Print(shot ? "screenshot: MQL5/Files/SMC857_snap.png" : "screenshot failed " + (string)GetLastError());
}
