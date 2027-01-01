// Driver: appended after the transpiled indicator, so it sees its globals (g_zones, ixS, st, ft ...).
// Output is line based (TAB separated); smc_sim.py turns it into the report.
SimEnv g_sim;
int g_simAlerts = 0;
std::vector<Arr<double>*> g_simBuf;
bool ObjectSetString(int64, const string &n, int prop, const string &v)
{
   if(prop != OBJPROP_TEXT) return true;
   g_sim.objText[n.s] = v.s;
   auto it = g_sim.objType.find(n.s);
   if(it != g_sim.objType.end() && it->second == OBJ_EDIT) SimLabel(n.s, v.s);
   return true;
}
string ObjectGetString(int64, const string &n, int) { auto it = g_sim.objText.find(n.s); return it == g_sim.objText.end() ? MStr() : MStr(it->second); }

static bool sOut = false, sLbl = false;      // first pass only / label log
static std::map<std::string, int64> sCnt;
static std::map<std::string, std::map<int, int>> sMod;       // module+side -> reject code -> bars
static std::unordered_set<uint64> sZone;
struct SimSig { int i; bool ix; int dir; std::string name; int score; double e, sl, tp1, tp3; std::string tgt; int gate; };
static std::vector<SimSig> sSig;
static std::map<std::string, int> sSet;      // ICT+ setup fate: "kind TAB fate" -> count
static int sFrom = 0;

void SimLabel(const std::string &n, const std::string &txt)
{
   if(sOut && sLbl && g_bi >= sFrom && g_bi > 0) printf("LBL\t%s\t%s\n", SimTime(gT[g_bi]).c_str(), txt.c_str());
}
#ifdef SIM_HAS_IX
// how: 0 = IxDel (erased while live: replaced by a newer zone, or pushed out by the 16-setup cap), 1 = IxEnd dead, 2 = IxEnd fired
void SIM_IXGONE(int i, int how)
{
   if(!sOut || g_bi < sFrom || ixS[i].st >= 3) return;
   std::string w = how == 2 ? "fired" : ixS[i].kind == 1 && ixS[i].st == 0 ? (how == 1 ? "zone never broken" : "zone replaced by a newer one")
      : how == 0 ? "PUSHED OUT by the 16-setup cap" : g_bi - ixS[i].at > SIM_LIFE ? (ixS[i].st == 1 ? "expired, no retest" : "expired after a retest")
      : ixS[i].st == 1 ? "invalidated, not in a retest" : "invalidated in a retest";
   sSet[std::to_string(ixS[i].kind) + "\t" + w]++;
}
#else
void SIM_IXGONE(int, int) {}
#endif
void SIM_IXTRY() { if(sOut && g_bi >= sFrom) sCnt["ix_try"]++; }
void SIM_BAR(const string bn, const string sn, const int rejL, const int rejS, const bool stpL, const bool stpS, const string stpNL, const string stpNS,
             const bool fillL, const bool fillS, const Sig &sl, const Sig &ss)
{
   if(!sOut || g_bi < sFrom) return;
   sCnt["bars"]++;
   auto c = [](const char *k, bool b) { if(b) sCnt[k]++; };
   c("choch", st.bullCHoCH || st.bearCHoCH); c("choch_real", (st.bullCHoCH || st.bearCHoCH) && g_cx.chochReal);
   c("bos", st.bullBOS || st.bearBOS); c("bos_strong", ft.dispBull || ft.dispBear);
   c("bos_weak", st.weakBullBOS || st.weakBearBOS); c("bos_int", st.internalBullBOS || st.internalBearBOS);
   c("cisd", st.cisdBull || st.cisdBear); c("fvg", ft.newBullFvg || ft.newBearFvg);
   c("sweep", ft.sweptHigh || ft.sweptLow); c("sweep_q", ft.sweptHighQ || ft.sweptLowQ);
   c("sess_ok", ft.sbSessOk); c("htf_bull", ft.htfBias == S_("BULL")); c("htf_bear", ft.htfBias == S_("BEAR"));
   for(int k = 0; k < ArraySize(g_zones); k++)
   {
      uint64 h = std::hash<std::string>()(g_zones[k].kind.s + (g_zones[k].bull ? "B" : "S") + std::to_string(g_zones[k].idx));
      if(sZone.insert(h).second && g_zones[k].kind != S_("SR")) sCnt["zone_" + g_zones[k].kind.s]++;
   }
   if(rejL != 1) sMod[bn.s == "" ? "fill" : bn.s + " L"][rejL]++;
   if(rejS != 1) sMod[sn.s == "" ? "fill" : sn.s + " S"][rejS]++;
   if(stpL) { sCnt["lim_sl"]++; sMod[stpNL.s + " L"][-1]++; }
   if(stpS) { sCnt["lim_sl"]++; sMod[stpNS.s + " S"][-1]++; }
   c("lim_arm", rejL == 9); c("lim_arm", rejS == 9); c("lim_fill", fillL); c("lim_fill", fillS);
   if(sl.name != S_("")) sSig.push_back({g_bi, false, 1, sl.name.s, sl.score, sl.entry, sl.sl, sl.tp1, sl.tp3, sl.tgt.s, ft.gateUp});
   if(ss.name != S_("")) sSig.push_back({g_bi, false, -1, ss.name.s, ss.score, ss.entry, ss.sl, ss.tp1, ss.tp3, ss.tgt.s, ft.gateDn});
   if(stpL || stpS) { bool L0 = stpL; sSig.push_back({g_bi, false, L0 ? 1 : -1, (L0 ? stpNL : stpNS).s, -1, 0, 0, 0, 0, "LIMSL", 0}); if(stpL && stpS) sSig.push_back({g_bi, false, -1, stpNS.s, -1, 0, 0, 0, 0, "LIMSL", 0}); }
#ifdef SIM_HAS_IX
   int g = ixSide == 1 ? ft.gateUp : ft.gateDn;
   if(ixSig != 0) { sCnt["ix_sig"]++; if(MathAbs(ixSig) == 2) sCnt["ix_star"]++; if(g == 1) sCnt["ix_warn"]++;
      sSig.push_back({g_bi, true, ixSide, ixName.s, MathAbs(ixSig), ixE, ixSL, ixTP1, ixTP3, "", g}); }
   c("ix_evt", ixEvBits != 0);
   static const char *ev[6] = {"ix_RB+", "ix_RB-", "ix_hCHoCH+", "ix_hCHoCH-", "ix_CISD+", "ix_CISD-"};
   for(int k = 0; k < 6; k++) if(ixEvBits & (1 << k)) sCnt[ev[k]]++;
#endif
}

static Arr<datetime> aT; static Arr<double> aO, aH, aL, aC; static Arr<int64> aV, aV2; static Arr<int> aSp;
static void Feed1(int n)      // chart arrays as the terminal passes them on the first tick of bar n-1 (forming bar = its open)
{
   int old = aT.n; int from = old > n ? 0 : std::max(old - 1, 0);
   aT.resize(n, 4096); aO.resize(n, 4096); aH.resize(n, 4096); aL.resize(n, 4096); aC.resize(n, 4096); aV.resize(n, 4096); aV2.resize(n, 4096); aSp.resize(n, 4096);
   for(int i = from; i < n; i++) { const SimBar &b = g_sim.bars[i]; aT.d[i] = b.t; aO.d[i] = b.o; aH.d[i] = b.h; aL.d[i] = b.l; aC.d[i] = b.c; aV.d[i] = b.v; aV2.d[i] = 0; aSp.d[i] = 0; }
   aH.d[n - 1] = aL.d[n - 1] = aC.d[n - 1] = aO.d[n - 1];
   for(auto *b : g_simBuf) if(b) b->resize(n, 4096);
   g_sim.now = n - 1;
}
static int Tick(int n, int prev) { Feed1(n); return OnCalculate(n, prev, aT, aO, aH, aL, aC, aV, aV2, aSp); }

int main(int argc, char **argv)
{
   std::string csv; int barsN = 0, liveN = 0; datetime from = 0, to = 0; bool panel = false, buf = false, logP = false;
   std::vector<std::string> sets;
   for(int a = 1; a < argc; a++)
   {
      std::string k = argv[a]; auto nx = [&]() { if(a + 1 >= argc) SimDie("missing value for " + k); return std::string(argv[++a]); };
      if(k == "--csv") csv = nx(); else if(k == "--sym") g_sim.sym = nx(); else if(k == "--digits") g_sim.digits = atoi(nx().c_str());
      else if(k == "--gmt") g_sim.gmt = atoi(nx().c_str()); else if(k == "--bars") barsN = atoi(nx().c_str()); else if(k == "--live") liveN = atoi(nx().c_str());
      else if(k == "--from") from = atoll(nx().c_str()); else if(k == "--to") to = atoll(nx().c_str());
      else if(k == "--tf") { std::string v = nx(); bool ok = false; for(const SimTf &x : SIM_TF) if(v == x.n) { g_sim.tf = x.p; ok = true; } if(!ok) SimDie("unknown timeframe " + v); }
      else if(k == "--set") sets.push_back(nx()); else if(k == "--labels") sLbl = true; else if(k == "--panel") panel = true; else if(k == "--buffers") buf = true; else if(k == "--log") logP = true;
      else SimDie("unknown option " + k);
   }
   FILE *f = fopen(csv.c_str(), "rb"); if(!f) SimDie("cannot open " + csv);
   char ln[256]; datetime p = 0;
   while(fgets(ln, 256, f))
   {
      long long t; long long v = 1; double o, h, l, c; if(sscanf(ln, "%lld,%lf,%lf,%lf,%lf,%lld", &t, &o, &h, &l, &c, &v) < 5) continue;
      if(to > 0 && t >= to) break;
      datetime b = SimTfOpen(t, g_sim.tf);
      if(g_sim.bars.empty() || b != p) { g_sim.bars.push_back({b, o, h, l, c, v}); p = b; }
      else { SimBar &q = g_sim.bars.back(); q.h = std::max(q.h, h); q.l = std::min(q.l, l); q.c = c; q.v += v; }
   }
   fclose(f);
   int n = (int)g_sim.bars.size(); if(n < 200) SimDie("fewer than 200 bars");
   g_sim.now = n - 1;
   i_calcBars = 100000000;
   for(auto &s : sets) { size_t e = s.find('='); if(e == std::string::npos || !SimSet_(s.substr(0, e), s.substr(e + 1))) SimDie("unknown input or value: " + s); }
   if(barsN > 0) i_calcBars = barsN;
   if(OnInit() != INIT_SUCCEEDED) SimDie("OnInit failed");
   sOut = true; g_sim.log = logP;
   sFrom = from > 0 ? (int)(std::lower_bound(g_sim.bars.begin(), g_sim.bars.end(), from, [](const SimBar &b, datetime t) { return b.t < t; }) - g_sim.bars.begin()) : 0;
   int r = Tick(n, 0); sOut = false; g_sim.log = false;
   if(r != n) SimDie("OnCalculate did not finish the history pass");
   int first = std::max(sFrom, std::max(n - 1 - i_calcBars, 0));
   printf("INFO\t%s\t%d\t%s\t%s\t%zu\n", g_htfName.s.c_str(), n - 1 - first, SimTime(g_sim.bars[first].t).c_str(), SimTime(g_sim.bars[n - 2].t).c_str(), g_sim.objPeak);
   for(auto &k : sCnt) printf("CNT\t%s\t%lld\n", k.first.c_str(), k.second);
   for(auto &m : sMod) for(auto &q : m.second) printf("MOD\t%s\t%d\t%d\n", m.first.c_str(), q.first, q.second);
#ifdef SIM_HAS_IX
   for(int k = 0; k < ArraySize(ixS); k++) if(ixS[k].st < 3) sSet[std::to_string(ixS[k].kind) + "\tstill open at the end"]++;
#endif
   for(auto &s : sSet) printf("SET\t%s\t%d\n", s.first.c_str(), s.second);
   // forward test on chart bars from the bar after the signal: SL first when both are touched
   for(auto &s : sSig)
   {
      if(s.tgt == "LIMSL") { printf("SIG\t%d\t%s\tM\t%d\t%s\t-1\t0\t0\t0\t0\tLIMSL\t0\tL\tL\tL\tL\n", s.i, SimTime(g_sim.bars[s.i].t).c_str(), s.dir, s.name.c_str()); continue; }
      double R = std::fabs(s.e - s.sl); double tg[4] = {s.e + s.dir * R, s.e + s.dir * 2 * R, s.e + s.dir * 3 * R, s.ix ? s.tp3 : s.tp1}; char res[4] = {'O', 'O', 'O', 'O'};
      for(int j = s.i + 1; j < n - 1; j++)
      {
         const SimBar &b = g_sim.bars[j]; bool open = false;
         bool hit = s.dir == 1 ? b.l <= s.sl : b.h >= s.sl;
         for(int k = 0; k < 4; k++) if(res[k] == 'O') { if(hit) res[k] = 'L'; else if(s.dir == 1 ? b.h >= tg[k] : b.l <= tg[k]) res[k] = 'W'; else open = true; }
         if(!open) break;
      }
      int dg = g_sim.digits;
      printf("SIG\t%d\t%s\t%s\t%d\t%s\t%d\t%.*f\t%.*f\t%.*f\t%.*f\t%s\t%d\t%c\t%c\t%c\t%c\n", s.i, SimTime(g_sim.bars[s.i].t).c_str(), s.ix ? "IX" : "M", s.dir, s.name.c_str(), s.score,
             dg, s.e, dg, s.sl, dg, s.tp1, dg, s.tp3, s.tgt.c_str(), s.gate, res[0], res[1], res[2], res[3]);
   }
   if(panel) for(int k = 0; k < 20; k++) { std::string a = (PFX + S_("P_n") + IntegerToString(k)).s, b = (PFX + S_("P_v") + IntegerToString(k)).s; if(g_sim.objText.count(a)) printf("PNL\t%s\t%s\n", g_sim.objText[a].c_str(), g_sim.objText[b].c_str()); }
   if(buf) for(int i = first; i < n - 1; i++) { printf("BUF\t%s", SimTime(g_sim.bars[i].t).c_str()); for(auto *b : g_simBuf) { double v = b->d[i]; if(v == EMPTY_VALUE || !std::isfinite(v)) printf("\t"); else printf("\t%.10g", v); } printf("\n"); }
   if(liveN > 0)
   {
      // live path: history pass on the first bars, then one new bar at a time with no later data visible
      std::vector<std::vector<double>> A; for(auto *b : g_simBuf) A.emplace_back(b->d, b->d + n - 1);
      int s0 = std::max(n - liveN, 200); aT.resize(0, 0);
      OnDeinit(0); if(OnInit() != INIT_SUCCEEDED) SimDie("OnInit failed");
      int prev = Tick(s0, 0);
      for(int k = s0 + 1; k <= n; k++) prev = Tick(k, prev);
      int64 cmp = 0, bad = 0; std::string firstBad;
      for(size_t q = 0; q < A.size(); q++) for(int i = 0; i < n - 1; i++)
      {
         double x = A[q][i], y = g_simBuf[q]->d[i]; bool ex = x == EMPTY_VALUE || !std::isfinite(x), ey = y == EMPTY_VALUE || !std::isfinite(y); cmp++;
         if(ex != ey || (!ex && std::fabs(x - y) > 1e-8 * std::max(1.0, std::fabs(x)))) { bad++; if(firstBad.empty()) { char z[160]; snprintf(z, 160, "buffer %zu at %s: history %.6g, live %.6g", q, SimTime(g_sim.bars[i].t).c_str(), x, y); firstBad = z; } }
      }
      printf("LIVE\t%d\t%lld\t%lld\t%s\t%d\n", n - s0, cmp, bad, firstBad.c_str(), g_simAlerts);
   }
   return 0;
}
