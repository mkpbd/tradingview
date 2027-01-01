// Small MQL5 runtime for running one indicator file offline (see ../lq_mt5.py sim). Same origin as the smc-mt5 skill shim.
// Covers only what the LQ MT5 indicator calls. Chart drawing is a name -> text store; prices come from a CSV.
#pragma once
#include <string>
#include <vector>
#include <map>
#include <unordered_map>
#include <unordered_set>
#include <set>
#include <algorithm>
#include <cmath>
#include <cfloat>
#include <cstdio>
#include <cstdlib>
#include <cstdint>
#include <initializer_list>
#include <type_traits>

typedef long long int64;
typedef int64 datetime;
typedef int color;
typedef unsigned int uint;
typedef unsigned char uchar;
typedef unsigned long long uint64;

struct MStr
{
   std::string s;
   MStr() {}
   MStr(const char *p) : s(p) {}
   MStr(const std::string &p) : s(p) {}
   MStr &operator+=(const MStr &o) { s += o.s; return *this; }
};
inline MStr operator+(const MStr &a, const MStr &b) { return MStr(a.s + b.s); }
inline bool operator==(const MStr &a, const MStr &b) { return a.s == b.s; }
inline bool operator!=(const MStr &a, const MStr &b) { return a.s != b.s; }
typedef MStr string;
#define S_(x) MStr(x)

[[noreturn]] inline void SimDie(const std::string &m) { fflush(stdout); fprintf(stderr, "SIM ERROR: %s\n", m.c_str()); exit(3); }

// dynamic array with the MQL5 "array out of range" stop
template<typename T> struct Arr
{
   T *d; int n, cap;
   Arr() : d(nullptr), n(0), cap(0) {}
   explicit Arr(int k) : d(nullptr), n(0), cap(0) { resize(k, 0); }
   Arr(std::initializer_list<T> l) : d(nullptr), n(0), cap(0) { resize((int)l.size(), 0); int i = 0; for(const T &v : l) d[i++] = v; }
   Arr(const Arr &o) : d(nullptr), n(0), cap(0) { *this = o; }
   Arr &operator=(const Arr &o) { if(this != &o) { resize(o.n, 0); for(int i = 0; i < n; i++) d[i] = o.d[i]; } return *this; }
   ~Arr() { delete[] d; }
   void resize(int k, int res)
   {
      if(k < 0) k = 0;
      if(k > cap) { int c = k + std::max(res, k / 2); T *q = new T[c](); for(int i = 0; i < n; i++) q[i] = d[i]; delete[] d; d = q; cap = c; }
      n = k;
   }
   void clear() { delete[] d; d = nullptr; n = cap = 0; }
   void chk(int64 i) const { if(i < 0 || i >= n) SimDie("array out of range: index " + std::to_string(i) + ", size " + std::to_string(n)); }
   T &operator[](int64 i) { chk(i); return d[i]; }
   const T &operator[](int64 i) const { chk(i); return d[i]; }
};
template<typename T> int  ArraySize(const Arr<T> &a) { return a.n; }
template<typename T> int  ArrayResize(Arr<T> &a, int n, int res = 0) { a.resize(n, res); return a.n; }
template<typename T> void ArrayFree(Arr<T> &a) { a.clear(); }
template<typename T, typename V> void ArrayInitialize(Arr<T> &a, V v) { for(int i = 0; i < a.n; i++) a.d[i] = (T)v; }
template<typename T> bool ArraySetAsSeries(const Arr<T> &, bool) { return true; }

template<typename A, typename B> typename std::common_type<A, B>::type MathMax(A a, B b) { typedef typename std::common_type<A, B>::type C; return (C)a > (C)b ? (C)a : (C)b; }
template<typename A, typename B> typename std::common_type<A, B>::type MathMin(A a, B b) { typedef typename std::common_type<A, B>::type C; return (C)a < (C)b ? (C)a : (C)b; }
template<typename A> A MathAbs(A a) { return a < 0 ? -a : a; }
inline double MathRound(double x) { return std::round(x); }
inline double MathCeil(double x) { return std::ceil(x); }
inline double MathFloor(double x) { return std::floor(x); }
inline double MathSqrt(double x) { return std::sqrt(x); }
inline double MathPow(double x, double y) { return std::pow(x, y); }
inline bool MathIsValidNumber(double x) { return std::isfinite(x); }

inline string IntegerToString(int64 v) { return MStr(std::to_string(v)); }
inline string DoubleToString(double v, int dg = 8) { char b[64]; snprintf(b, 64, "%.*f", dg, v); return MStr(b); }
inline int  StringLen(const string &s) { return (int)s.s.size(); }
inline int  StringFind(const string &s, const string &p, int from = 0) { size_t k = s.s.find(p.s, from); return k == std::string::npos ? -1 : (int)k; }
inline string StringSubstr(const string &s, int a, int n = -1) { return a >= (int)s.s.size() ? MStr() : MStr(s.s.substr(a, n < 0 ? std::string::npos : (size_t)n)); }
inline int64 StringToInteger(const string &s) { return atoll(s.s.c_str()); }
inline double StringToDouble(const string &s) { return atof(s.s.c_str()); }
inline int StringReplace(string &s, const string &a, const string &b)
{ int c = 0; size_t k = 0; if(a.s.empty()) return 0; while((k = s.s.find(a.s, k)) != std::string::npos) { s.s.replace(k, a.s.size(), b.s); k += b.s.size(); c++; } return c; }
inline bool StringToUpper(string &s) { for(char &c : s.s) if(c >= 'a' && c <= 'z') c -= 32; return true; }

#define EMPTY_VALUE DBL_MAX
#define INIT_SUCCEEDED 0
#define INIT_FAILED 1

enum ENUM_TIMEFRAMES { PERIOD_CURRENT = 0, PERIOD_M1 = 1, PERIOD_M2 = 2, PERIOD_M3 = 3, PERIOD_M4 = 4, PERIOD_M5 = 5, PERIOD_M6 = 6, PERIOD_M10 = 10,
   PERIOD_M12 = 12, PERIOD_M15 = 15, PERIOD_M20 = 20, PERIOD_M30 = 30, PERIOD_H1 = 16385, PERIOD_H2 = 16386, PERIOD_H3 = 16387, PERIOD_H4 = 16388,
   PERIOD_H6 = 16390, PERIOD_H8 = 16392, PERIOD_H12 = 16396, PERIOD_D1 = 16408, PERIOD_W1 = 32769, PERIOD_MN1 = 49153 };
struct SimTf { ENUM_TIMEFRAMES p; int sec; const char *n; };
static const SimTf SIM_TF[] = { {PERIOD_M1, 60, "M1"}, {PERIOD_M2, 120, "M2"}, {PERIOD_M3, 180, "M3"}, {PERIOD_M4, 240, "M4"}, {PERIOD_M5, 300, "M5"},
   {PERIOD_M6, 360, "M6"}, {PERIOD_M10, 600, "M10"}, {PERIOD_M12, 720, "M12"}, {PERIOD_M15, 900, "M15"}, {PERIOD_M20, 1200, "M20"}, {PERIOD_M30, 1800, "M30"},
   {PERIOD_H1, 3600, "H1"}, {PERIOD_H2, 7200, "H2"}, {PERIOD_H3, 10800, "H3"}, {PERIOD_H4, 14400, "H4"}, {PERIOD_H6, 21600, "H6"}, {PERIOD_H8, 28800, "H8"},
   {PERIOD_H12, 43200, "H12"}, {PERIOD_D1, 86400, "D1"}, {PERIOD_W1, 604800, "W1"}, {PERIOD_MN1, 2592000, "MN1"} };

struct SimBar { datetime t; double o, h, l, c; };
struct SimEnv
{
   ENUM_TIMEFRAMES tf = PERIOD_M5;
   std::string sym = "XAUUSD";
   int digits = 2;
   int gmt = 2, dst = 0;          // winter offset of the server clock; its summer time: 0 none, 1 US dates, 2 EU dates
   std::vector<SimBar> bars;      // chart bars, last one = forming
   int now = 0;                   // index of the forming bar the indicator may see
   std::unordered_map<std::string, std::string> objText;
   std::unordered_map<std::string, int> objType;
   size_t objPeak = 0;
   std::set<std::string> hidden;  // OBJ_NO_PERIODS: kept by the terminal, not drawn
};
extern SimEnv g_sim;
#define _Symbol MStr(g_sim.sym)
#define _Digits (g_sim.digits)
#define _Point  (std::pow(10.0, -g_sim.digits))
#define _Period (g_sim.tf)
inline ENUM_TIMEFRAMES Period() { return g_sim.tf; }
inline int PeriodSeconds(ENUM_TIMEFRAMES p = PERIOD_CURRENT) { if(p == PERIOD_CURRENT) p = g_sim.tf; for(const SimTf &x : SIM_TF) if(x.p == p) return x.sec; SimDie("PeriodSeconds"); }
inline string EnumToString(ENUM_TIMEFRAMES p) { for(const SimTf &x : SIM_TF) if(x.p == p) return MStr(std::string("PERIOD_") + x.n); return MStr("PERIOD_CURRENT"); }

struct MqlDateTime { int year, mon, day, hour, min, sec, day_of_week, day_of_year; };
inline int64 SimDays(int y, int m, int d) { y -= m <= 2; int64 era = (y >= 0 ? y : y - 399) / 400; unsigned yoe = (unsigned)(y - era * 400);
   unsigned doy = (153 * (m + (m > 2 ? -3 : 9)) + 2) / 5 + d - 1, doe = yoe * 365 + yoe / 4 - yoe / 100 + doy; return era * 146097 + (int64)doe - 719468; }
inline datetime StructToTime(const MqlDateTime &s) { return SimDays(s.year, s.mon, s.day) * 86400 + s.hour * 3600 + s.min * 60 + s.sec; }
inline bool TimeToStruct(datetime t, MqlDateTime &s)
{
   int64 z = t / 86400, r = t % 86400; if(r < 0) { r += 86400; z--; }
   s.day_of_week = (int)(((z + 4) % 7 + 7) % 7);
   int64 zz = z + 719468, era = (zz >= 0 ? zz : zz - 146096) / 146097; unsigned doe = (unsigned)(zz - era * 146097);
   unsigned yoe = (doe - doe / 1460 + doe / 36524 - doe / 146096) / 365; int64 y = (int64)yoe + era * 400; unsigned doy = doe - (365 * yoe + yoe / 4 - yoe / 100);
   unsigned mp = (5 * doy + 2) / 153; s.day = (int)(doy - (153 * mp + 2) / 5 + 1); s.mon = (int)(mp < 10 ? mp + 3 : mp - 9); s.year = (int)(y + (s.mon <= 2));
   s.hour = (int)(r / 3600); s.min = (int)(r % 3600 / 60); s.sec = (int)(r % 60); s.day_of_year = (int)(z - SimDays(s.year, 1, 1)); return true;
}
inline std::string SimTime(datetime t) { MqlDateTime s; TimeToStruct(t, s); char b[32]; snprintf(b, 32, "%04d.%02d.%02d %02d:%02d", s.year, s.mon, s.day, s.hour, s.min); return b; }
inline string TimeToString(datetime t, int = 0) { return MStr(SimTime(t)); }
inline datetime TimeCurrent() { return g_sim.bars[g_sim.now].t; }
inline datetime TimeTradeServer() { return TimeCurrent(); }
inline datetime SimSunday(int y, int m, int n) { int64 d = SimDays(y, m, n ? 1 : 31); return (n ? d + (7 - (d + 4) % 7) % 7 + 7 * (n - 1) : d - (d + 4) % 7) * 86400; }   // n-th Sunday; 0 = last (31-day month)
inline datetime TimeGMT()
{
   datetime u = TimeCurrent() - g_sim.gmt * 3600; if(!g_sim.dst) return u;
   MqlDateTime s; TimeToStruct(u, s); bool us = g_sim.dst == 1;
   datetime on = us ? SimSunday(s.year, 3, 2) + 7 * 3600 : SimSunday(s.year, 3, 0) + 3600, off = us ? SimSunday(s.year, 11, 1) + 6 * 3600 : SimSunday(s.year, 10, 0) + 3600;
   return u - 3600 >= on && u - 3600 < off ? u - 3600 : u;
}
enum { MQL_TESTER = 6 }; enum { SUNDAY = 0 };
inline int64 MQLInfoInteger(int) { return 0; }                                                     // the simulator plays a live chart, not the tester
inline bool SymbolInfoSessionTrade(const string &, int, unsigned, datetime &, datetime &) { return false; }
enum { TERMINAL_CONNECTED = 6 }; inline int64 TerminalInfoInteger(int) { return 1; }
enum { ACCOUNT_SERVER = 3 }; inline string AccountInfoString(int) { return MStr(std::string("MetaQuotes-Demo")); }
inline uint64 GetTickCount64() { return 123456; }

inline datetime SimTfOpen(datetime t, ENUM_TIMEFRAMES tf)
{
   if(tf == PERIOD_MN1) { MqlDateTime s; TimeToStruct(t, s); return SimDays(s.year, s.mon, 1) * 86400; }
   if(tf == PERIOD_W1) { int64 d = t / 86400; return (d - ((d + 4) % 7 + 7) % 7) * 86400; }     // weeks open on Sunday 00:00
   int p = PeriodSeconds(tf); return t / p * p;
}
struct MqlRates { datetime time; double open, high, low, close; int64 tick_volume; int spread; int64 real_volume; };
// candles of tf built from the chart bars the indicator may see (the forming one is partial, as on a live chart)
inline int CopyRates(const string &, ENUM_TIMEFRAMES tf, datetime from, datetime to, Arr<MqlRates> &out)
{
   static std::map<int, std::pair<int, std::vector<MqlRates>>> cache;       // tf -> (closed chart bars used, candles)
   auto &c = cache[(int)tf];
   int upto = g_sim.now;
   if(c.first > upto) { c.first = 0; c.second.clear(); }
   auto add = [&](std::vector<MqlRates> &v, const SimBar &b) {
      datetime t = SimTfOpen(b.t, tf);
      if(v.empty() || v.back().time != t) { MqlRates r = {t, b.o, b.h, b.l, b.c, 1, 0, 0}; v.push_back(r); }
      else { MqlRates &r = v.back(); r.high = std::max(r.high, b.h); r.low = std::min(r.low, b.l); r.close = b.c; } };
   for(; c.first < upto; c.first++) add(c.second, g_sim.bars[c.first]);
   const SimBar &f = g_sim.bars[upto];
   SimBar fb = {f.t, f.o, f.o, f.o, f.o};
   datetime ft0 = SimTfOpen(f.t, tf);
   std::vector<MqlRates> &v = c.second;
   int a = (int)(std::lower_bound(v.begin(), v.end(), from, [](const MqlRates &r, datetime t) { return r.time < t; }) - v.begin());
   int n = (int)v.size() - a;
   bool extra = v.empty() || v.back().time != ft0;
   out.resize(n + (extra ? 1 : 0), 64);
   for(int i = 0; i < n; i++) out.d[i] = v[a + i];
   if(extra) { MqlRates r = {ft0, fb.o, fb.o, fb.o, fb.o, 1, 0, 0}; out.d[n] = r; }
   else { out.d[n - 1].high = std::max(out.d[n - 1].high, fb.o); out.d[n - 1].low = std::min(out.d[n - 1].low, fb.o); out.d[n - 1].close = fb.o; }
   int keep = out.n; while(keep > 0 && out.d[keep - 1].time > to) keep--;
   if(keep < out.n) out.resize(keep, 64);
   return out.n;
}

// ---- chart objects: text store only ----
void SimLabel(const std::string &n, const std::string &txt);
template<typename... A> bool ObjectCreate(int64, const string &n, int type, A...) { g_sim.objType[n.s] = type; g_sim.objText[n.s] = ""; g_sim.objPeak = std::max(g_sim.objPeak, g_sim.objType.size()); return true; }
void SimHide(const std::string &n, int prop, int64 v);
template<typename... A> bool ObjectSetInteger(int64, const string &, int, int, int64, A...) { return true; }     // property with a modifier
inline bool ObjectSetInteger(int64, const string &n, int prop, int64 v) { SimHide(n.s, prop, v); return true; }
template<typename... A> bool ObjectSetDouble(int64, const string &, int, A...) { return true; }
template<typename... A> bool ObjectMove(int64, const string &, A...) { return true; }
inline bool ObjectDelete(int64, const string &n) { g_sim.objText.erase(n.s); return g_sim.objType.erase(n.s) > 0; }
inline int  ObjectsDeleteAll(int64, const string &) { g_sim.objText.clear(); g_sim.objType.clear(); return 0; }
inline int  ObjectFind(int64, const string &n) { return g_sim.objType.count(n.s) ? 0 : -1; }
bool ObjectSetString(int64, const string &n, int prop, const string &v);
string ObjectGetString(int64, const string &n, int prop);
template<typename... A> int64  ChartGetInteger(A...) { return 0; }
template<typename... A> double ChartGetDouble(A...) { return 0; }
template<typename... A> bool ChartSetInteger(A...) { return true; }
template<typename... A> bool ChartSetDouble(A...) { return true; }
inline bool ChartTimePriceToXY(int64, int, datetime, double, int &x, int &y) { x = 0; y = 0; return false; }
inline void ChartRedraw(int64 = 0) {} inline bool EventSetTimer(int) { return true; } inline void EventKillTimer() {}
inline bool TextSetFont(const string &, int) { return true; }
inline bool TextGetSize(const string &s, uint &w, uint &h) { w = (uint)s.s.size() * 6; h = 12; return true; }
inline uint ColorToARGB(color c, uchar a = 255) { return ((uint)a << 24) | (uint)c; }
struct CCanvas
{
   template<typename... A> bool CreateBitmapLabel(A...) { return true; }
   template<typename... A> void FillRectangle(A...) {}
   int Width() { return 0; } int Height() { return 0; }
   void Resize(int, int) {} void Erase(uint) {} void Update(bool = true) {} void Destroy() {}
};
extern int g_simAlerts;
inline void Alert(const string &) { g_simAlerts++; }
inline bool SendNotification(const string &) { return true; }
inline int GetLastError() { return 0; }
template<typename... A> void Print(A...) {}
extern std::vector<Arr<double>*> g_simBuf;
template<typename... A> bool SetIndexBuffer(int i, Arr<double> &b, A...) { if((int)g_simBuf.size() <= i) g_simBuf.resize(i + 1, nullptr); g_simBuf[i] = &b; return true; }
template<typename... A> bool PlotIndexSetDouble(A...) { return true; }
template<typename... A> bool PlotIndexSetInteger(A...) { return true; }
inline bool IndicatorSetString(int, const string &) { return true; }
template<typename... A> bool IndicatorSetInteger(A...) { return true; }
// ---- calls only the LQ indicator makes
#define INVALID_HANDLE (-1)
inline int StringGetCharacter(const string &s, int i) { return i >= 0 && i < (int)s.s.size() ? (uchar)s.s[i] : 0; }
inline int StringSplit(const string &s, int sep, Arr<string> &out)
{ out.resize(0, 0); size_t a = 0; for(;;) { size_t b = s.s.find((char)sep, a); out.resize(out.n + 1, 8); out.d[out.n - 1] = MStr(s.s.substr(a, b == std::string::npos ? b : b - a)); if(b == std::string::npos) return out.n; a = b + 1; } }
template<typename... A> int64  ObjectGetInteger(int64, const string &, int, A...) { return 0; }
template<typename... A> double ObjectGetDouble(int64, const string &, int, A...) { return 0; }
inline double SymbolInfoDouble(const string &, int) { return std::pow(10.0, -g_sim.digits); }      // tick size; tick value is not real (lots text only)
