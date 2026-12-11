//+------------------------------------------------------------------+
//|                                        SMC_v8.5.8_VisSnap.mq5    |
//|  Strategy Tester VISUAL mode: shows SMC_v8.5.8_MT5 (default      |
//|  inputs) on the tester chart and, at the end of the test, saves  |
//|  a screenshot + ICT+ counts to the agent's MQL5/Files folder     |
//|  (Tester/Agent-.../MQL5/Files/SMC858_vis.png / .txt).            |
//+------------------------------------------------------------------+
#property version "1.00"

#define IND   "SMC\\SMC_v8.5.8_MT5"
#define PFX   "SMC858_"

input int i_w = 1800;   // Screenshot width
input int i_h = 950;    // Screenshot height
input datetime i_at = D'2026.12.01 21:00';   // Take the screenshot at this tester time (0 = at the end)

bool shot = false;

int h = INVALID_HANDLE;

int OnInit()
{
   h = iCustom(_Symbol, _Period, IND);
   if(h == INVALID_HANDLE) { Print("iCustom failed ", GetLastError()); return INIT_FAILED; }
   return INIT_SUCCEEDED;
}

void OnTick()
{
   double v[1];
   CopyBuffer(h, 14, 1, 1, v);      // keep the indicator calculated bar by bar
   if(!shot && i_at > 0 && TimeCurrent() >= i_at)
   {
      ChartRedraw();
      shot = ChartScreenShot(0, "SMC858_vis.png", i_w, i_h, ALIGN_RIGHT);
      Print("screenshot at ", TimeToString(TimeCurrent()), shot ? " ok" : " failed " + (string)GetLastError());
   }
}

void OnDeinit(const int reason)
{
   int n = Bars(_Symbol, _Period);
   double sg[], ev[];
   int cs = CopyBuffer(h, 14, 0, n, sg), ce = CopyBuffer(h, 15, 0, n, ev);
   int nb = 0, ns = 0, ne = 0;
   for(int i = 0; i < MathMin(cs, ce); i++)
   {
      if(sg[i] != EMPTY_VALUE) { if(sg[i] > 0) nb++; else ns++; }
      if(ev[i] != EMPTY_VALUE) ne++;
   }
   int obj = 0;
   for(int i = ObjectsTotal(0, -1, -1) - 1; i >= 0; i--) if(StringFind(ObjectName(0, i, -1, -1), PFX) == 0) obj++;
   string rep = StringFormat("SMC v8.5.8 visual %s %s: ICT+ BUY bars=%d SELL bars=%d event bars=%d, objects %s*=%d",
                             _Symbol, EnumToString(_Period), nb, ns, ne, PFX, obj);
   ChartRedraw();
   if(!shot) shot = ChartScreenShot(0, "SMC858_vis.png", i_w, i_h, ALIGN_RIGHT);
   int f = FileOpen("SMC858_vis.txt", FILE_WRITE | FILE_TXT | FILE_ANSI);
   if(f != INVALID_HANDLE) { FileWriteString(f, rep); FileClose(f); }
   Print(rep, shot ? " · screenshot SMC858_vis.png" : " · screenshot failed " + (string)GetLastError());
}
