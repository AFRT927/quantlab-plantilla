//+------------------------------------------------------------------+
//| QL_SpreadSimbolo.mq5 — QuantLab (ADR-0030)                       |
//| Crea un símbolo personalizado copia del original con el spread   |
//| multiplicado por QL_Factor, para medir la sensibilidad de una    |
//| estrategia al spread en el Strategy Tester.                      |
//|                                                                  |
//| - El bid no cambia (las velas y las señales son las mismas); el  |
//|   ask pasa a bid + (ask - bid) * factor.                         |
//| - Copia barras M1 (con su campo spread escalado) desde antes del  |
//|   inicio, para el calentamiento de indicadores, y, si QL_Ticks,  |
//|   los ticks reales del rango.                                     |
//| - Escribe el resultado en Common\Files\QuantLab\spread-<tag>.json |
//|   y cierra el terminal. No envía órdenes: solo crea datos.        |
//+------------------------------------------------------------------+
#property copyright "QuantLab"
#property version   "1.00"

input string QL_Origen            = "";
input string QL_Destino           = "";
input double QL_Factor            = 1.0;
input string QL_Desde             = "";     // AAAA.MM.DD
input string QL_Hasta             = "";     // AAAA.MM.DD (inclusive)
input int    QL_CalentamientoDias = 400;
input bool   QL_Ticks             = true;
input string QL_Tag               = "";

string g_error = "";

void EscribirResultado(const bool ok, const long ticks, const long barras)
  {
   string ruta = "QuantLab\\spread-" + QL_Tag + ".json";
   int h = FileOpen(ruta, FILE_WRITE | FILE_TXT | FILE_ANSI | FILE_COMMON);
   if(h == INVALID_HANDLE)
      return;
   string err = g_error;
   StringReplace(err, "\"", "'");
   StringReplace(err, "\\", "/");
   string texto = "{\"ok\": " + (ok ? "true" : "false") +
                  ", \"ticks\": " + IntegerToString(ticks) +
                  ", \"barras\": " + IntegerToString(barras) +
                  ", \"error\": \"" + err + "\"}";
   FileWriteString(h, texto);
   FileClose(h);
  }

bool CrearSimbolo()
  {
   bool personalizado = false;
   if(SymbolExist(QL_Destino, personalizado))
     {
      if(!personalizado)
        {
         g_error = "el destino ya existe y no es un símbolo personalizado";
         return false;
        }
      SymbolSelect(QL_Destino, false);
      if(!CustomSymbolDelete(QL_Destino))
        {
         g_error = "no se pudo borrar el símbolo personalizado previo (error " + IntegerToString(GetLastError()) + ")";
         return false;
        }
     }
   if(!CustomSymbolCreate(QL_Destino, "QuantLab", QL_Origen))
     {
      g_error = "CustomSymbolCreate falló (error " + IntegerToString(GetLastError()) + ")";
      return false;
     }
   return true;
  }

long CopiarBarras(const datetime d0, const datetime d1)
  {
   long total = 0;
   const int paso = 30 * 86400;
   datetime a = d0 - (datetime)((long)QL_CalentamientoDias * 86400);
   while(a <= d1)
     {
      datetime b = a + paso - 60;
      if(b > d1)
         b = d1;
      MqlRates r[];
      int n = 0;
      for(int intento = 0; intento < 5; intento++)
        {
         n = CopyRates(QL_Origen, PERIOD_M1, a, b, r);
         if(n > 0)
            break;
         Sleep(2000);           // el terminal puede estar cargando la historia
        }
      if(n > 0)
        {
         for(int i = 0; i < n; i++)
            r[i].spread = (int)MathRound(r[i].spread * QL_Factor);
         if(CustomRatesReplace(QL_Destino, a, b, r) < 0)
           {
            g_error = "CustomRatesReplace falló (error " + IntegerToString(GetLastError()) + ")";
            return -1;
           }
         total += n;
        }
      a = b + 60;
     }
   return total;
  }

long CopiarTicks(const datetime d0, const datetime d1)
  {
   long total = 0;
   const int paso = 7 * 86400;
   int digitos = (int)SymbolInfoInteger(QL_Origen, SYMBOL_DIGITS);
   datetime a = d0;
   while(a <= d1)
     {
      datetime b = a + paso - 1;
      if(b > d1)
         b = d1;
      ulong desde_msc = (ulong)a * 1000;
      ulong hasta_msc = (ulong)b * 1000 + 999;
      MqlTick t[];
      int n = 0;
      for(int intento = 0; intento < 5; intento++)
        {
         n = CopyTicksRange(QL_Origen, t, COPY_TICKS_ALL, desde_msc, hasta_msc);
         if(n > 0)
            break;
         Sleep(2000);
        }
      if(n > 0)
        {
         for(int i = 0; i < n; i++)
           {
            if(t[i].bid > 0 && t[i].ask > 0)
               t[i].ask = NormalizeDouble(t[i].bid + (t[i].ask - t[i].bid) * QL_Factor, digitos);
           }
         if(CustomTicksReplace(QL_Destino, (long)desde_msc, (long)hasta_msc, t) < 0)
           {
            g_error = "CustomTicksReplace falló (error " + IntegerToString(GetLastError()) + ")";
            return -1;
           }
         total += n;
        }
      a = b + 1;
     }
   return total;
  }

void OnStart()
  {
   long ticks = 0, barras = 0;
   bool ok = false;
   datetime d0 = StringToTime(QL_Desde);
   datetime d1 = StringToTime(QL_Hasta) + 86399;
   if(QL_Origen == "" || QL_Destino == "" || QL_Tag == "" || d0 <= 0 || d1 <= d0 || QL_Factor < 0)
      g_error = "parámetros incompletos o inválidos";
   else
      if(CrearSimbolo())
        {
         barras = CopiarBarras(d0, d1);
         if(barras >= 0 && QL_Ticks)
            ticks = CopiarTicks(d0, d1);
         ok = (barras > 0 && ticks >= 0 && g_error == "");
         if(barras == 0 && g_error == "")
            g_error = "el servidor no devolvió barras M1 del origen en ese rango";
         SymbolSelect(QL_Destino, true);
        }
   EscribirResultado(ok, ticks, barras);
   TerminalClose(0);
  }
//+------------------------------------------------------------------+
