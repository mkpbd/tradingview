// Driver: appended after the translated, probed indicator. Plays the same three instances as the tester EA in lq_mt5.py
// (A = bar by bar, B = one pass from A's first bar, C = one pass with --bars of history) and prints the same lines.
SimEnv g_sim;
int g_simAlerts = 0;
std::vector<Arr<double>*> g_simBuf;
void SimHide(const std::string &n, int prop, int64 v) { if(prop == OBJPROP_TIMEFRAMES && n.find("_t") != std::string::npos) { if(v == OBJ_NO_PERIODS) g_sim.hidden.insert(n); else g_sim.hidden.erase(n); } }
bool ObjectSetString(int64, const string &n, int prop, const string &v) { if(prop == OBJPROP_TEXT) g_sim.objText[n.s] = v.s; return true; }
string ObjectGetString(int64, const string &n, int) { auto it = g_sim.objText.find(n.s); return it == g_sim.objText.end() ? MStr() : MStr(it->second); }
static bool sOut = false;
void SimEvent(const string &s) { if(sOut && lqt_on) printf("EV|%s|%s\n", SimTime(gT[g_bi]).c_str(), s.s.c_str()); }

static Arr<datetime> aT; static Arr<double> aO, aH, aL, aC; static Arr<int64> aV, aV2; static Arr<int> aSp;
static void Feed1(int n)      // chart arrays as the terminal passes them on the first tick of bar n-1 (forming bar = its open)
{
   int from = aT.n > n ? 0 : std::max(aT.n - 1, 0);
   aT.resize(n, 4096); aO.resize(n, 4096); aH.resize(n, 4096); aL.resize(n, 4096); aC.resize(n, 4096); aV.resize(n, 4096); aV2.resize(n, 4096); aSp.resize(n, 4096);
   for(int i = from; i < n; i++) { const SimBar &b = g_sim.bars[i]; aT.d[i] = b.t; aO.d[i] = b.o; aH.d[i] = b.h; aL.d[i] = b.l; aC.d[i] = b.c; aV.d[i] = 1; aV2.d[i] = 0; aSp.d[i] = 0; }
   aH.d[n - 1] = aL.d[n - 1] = aC.d[n - 1] = aO.d[n - 1];
   for(auto *b : g_simBuf) if(b) b->resize(n, 4096);
   g_sim.now = n - 1;
}
static int Tick(int n, int prev) { Feed1(n); return OnCalculate(n, prev, aT, aO, aH, aL, aC, aV, aV2, aSp); }
static bool Emp(double v) { return v == EMPTY_VALUE || !std::isfinite(v); }
typedef std::vector<std::vector<double>> Snap;
static Snap Grab(int n) { Snap s; for(auto *b : g_simBuf) s.emplace_back(b->d, b->d + n - 1); return s; }
static Snap Pass(int n, int bars)      // one history pass in the same process: also proves that ResetState() clears everything
{
   OnDeinit(0); i_calcBars = bars; if(OnInit() != INIT_SUCCEEDED) SimDie("OnInit failed");
   if(Tick(n, 0) != n) SimDie("OnCalculate did not finish the history pass");
   return Grab(n);
}
static void Cmp(const Snap &a, const Snap &b, const char *tag, int m)
{
   static const char *nm[7] = {"SIGNAL", "SETUP STAGE", "TRADE SL", "HTF BIAS", "ENTRY", "NEXT DEMAND", "NEXT SUPPLY"};
   int nb = (int)a.size(), base = nb - 7;
   for(int q = 0; q < nb; q++)
   {
      int n = (int)a[q].size(), bad = 0, na = 0, nc = 0, both = 0; std::string first;
      for(int i = std::max(n - m, 0); i < n; i++)
      {
         double x = a[q][i], y = b[q][i]; bool ex = Emp(x), ey = Emp(y);
         if(q == base) { bool p = !ex && x != 0, r = !ey && y != 0; na += p; nc += r; both += p && r && x * y > 0; }
         if(ex != ey || (!ex && std::fabs(x - y) > 1e-8 * std::max(1.0, std::fabs(x)))) { bad++; if(first.empty()) { char z[160]; snprintf(z, 160, "%s %.5f vs %.5f", SimTime(g_sim.bars[i].t).c_str(), ex ? 0 : x, ey ? 0 : y); first = z; } }
      }
      printf("%s|%s|%d|%d|%s|%d/%d/%d\n", tag, q < base ? ("plot " + std::to_string(q)).c_str() : nm[q - base], bad, std::min(m, n), first.c_str(), na, nc, both);
   }
}
static void PrintTable(const char *id, int rows)
{
   for(int r = 0; r < rows; r++)
   {
      std::string c[2];
      for(int k = 0; k < 2; k++) for(int q = 0; q < 4; q++)
      {
         auto it = g_sim.objText.find((PFX + MStr(id) + MStr(k ? "_t1_" : "_t0_") + IntegerToString(r) + MStr("_") + IntegerToString(q)).s);
         if(it != g_sim.objText.end() && !g_sim.hidden.count(it->first) && it->second != "" && it->second != " ") c[k] += (c[k].empty() ? "" : " // ") + it->second;
      }
      if(!c[0].empty()) printf("PNL|%s|%s\n", c[0].c_str(), c[1].c_str());
   }
}

int main(int argc, char **argv)
{
   std::string csv; int bars = 5000; datetime from = 0, to = 0; bool panel = false, one = false;
   std::vector<std::string> sets;
   for(int a = 1; a < argc; a++)
   {
      std::string k = argv[a]; auto nx = [&]() { if(a + 1 >= argc) SimDie("missing value for " + k); return std::string(argv[++a]); };
      if(k == "--csv") csv = nx(); else if(k == "--sym") g_sim.sym = nx(); else if(k == "--digits") g_sim.digits = atoi(nx().c_str());
      else if(k == "--gmt") g_sim.gmt = atoi(nx().c_str()); else if(k == "--dst") g_sim.dst = atoi(nx().c_str()); else if(k == "--bars") bars = atoi(nx().c_str());
      else if(k == "--from") from = atoll(nx().c_str()); else if(k == "--to") to = atoll(nx().c_str());
      else if(k == "--tf") { std::string v = nx(); bool ok = false; for(const SimTf &x : SIM_TF) if(v == x.n) { g_sim.tf = x.p; ok = true; } if(!ok) SimDie("unknown timeframe " + v); }
      else if(k == "--set") sets.push_back(nx()); else if(k == "--panel") panel = true; else if(k == "--quick") one = true;
      else SimDie("unknown option " + k);
   }
   FILE *f = fopen(csv.c_str(), "rb"); if(!f) SimDie("cannot open " + csv);
   char ln[256]; datetime p = 0;
   while(fgets(ln, 256, f))
   {
      long long t; double o, h, l, c; if(sscanf(ln, "%lld,%lf,%lf,%lf,%lf", &t, &o, &h, &l, &c) != 5) continue;
      if(to > 0 && t >= to) break;
      datetime b = SimTfOpen(t, g_sim.tf);
      if(g_sim.bars.empty() || b != p) { g_sim.bars.push_back({b, o, h, l, c}); p = b; }
      else { SimBar &q = g_sim.bars.back(); q.h = std::max(q.h, h); q.l = std::min(q.l, l); q.c = c; }
   }
   fclose(f);
   int n = (int)g_sim.bars.size();
   int n0 = (int)(std::lower_bound(g_sim.bars.begin(), g_sim.bars.end(), from, [](const SimBar &b, datetime t) { return b.t < t; }) - g_sim.bars.begin()) + 1;
   if(n0 < 200 || n0 >= n) SimDie("the live window needs at least 200 bars before --from and 1 after it; the data starts " + SimTime(g_sim.bars.empty() ? 0 : g_sim.bars[0].t));
   for(auto &s : sets) { size_t e = s.find('='); if(e == std::string::npos || !SimSet_(s.substr(0, e), s.substr(e + 1))) SimDie("unknown input or value: " + s); }
   i_calcBars = bars;
   Feed1(n0);
   if(OnInit() != INIT_SUCCEEDED) SimDie("OnInit failed");
   sOut = true;
   int prev = Tick(n0, 0);
   if(prev != n0) SimDie("OnCalculate did not finish the history pass");
   int nb = (int)g_simBuf.size(), s = 0;
   while(s < n0 && Emp(g_simBuf[nb - 6]->d[s])) s++;
   for(int k = n0 + 1; k <= n; k++) prev = Tick(k, prev);
   sOut = false;
   printf("INFO|offline M1 export|%s|%s|%d|%d\n", SimTime(g_sim.bars[n0 - 1].t).c_str(), SimTime(g_sim.bars[n - 2].t).c_str(), n - n0, n);
   if(panel) { PrintTable("D", 16); PrintTable("G", 5); }
   if(!one)
   {
      Snap A = Grab(n);
      Cmp(A, Pass(n, n - 1 - s), "AB", n - 1 - s);
      Cmp(A, Pass(n, bars - 1), "AC", std::min(n - n0, bars - 1000));
   }
   printf("DONE\n");
   return 0;
}
