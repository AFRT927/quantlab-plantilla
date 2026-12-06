//+------------------------------------------------------------------+
//| QL_Ejemplo_Cruce.mq5 — QuantLab                                  |
//| EA de EJEMPLO para validar la cadena del laboratorio (descarga,  |
//| compilación, probador, exportación y registro). No es una        |
//| estrategia recomendada ni tiene ventaja esperada.                |
//| Cruce de medias simples evaluado solo con velas cerradas         |
//| (índices 1 y 2): no usa la vela en curso (sin anticipación).     |
//+------------------------------------------------------------------+
#property strict
#property description "Ejemplo QuantLab: cruce de medias en velas cerradas"

#include <Trade\Trade.mqh>
#include <QuantLab\Exportador.mqh>

input int    MediaRapida = 10;     // Periodo de la media rápida
input int    MediaLenta  = 30;     // Periodo de la media lenta
input double Lotes       = 0.10;   // Volumen por operación
input long   Magico      = 270001; // Número mágico

CTrade   trade;
int      hRapida = INVALID_HANDLE, hLenta = INVALID_HANDLE;
datetime ultimaVela = 0;

int OnInit()
  {
   if(MediaRapida <= 0 || MediaLenta <= MediaRapida)
      return INIT_PARAMETERS_INCORRECT;
   hRapida = iMA(_Symbol, _Period, MediaRapida, 0, MODE_SMA, PRICE_CLOSE);
   hLenta  = iMA(_Symbol, _Period, MediaLenta, 0, MODE_SMA, PRICE_CLOSE);
   if(hRapida == INVALID_HANDLE || hLenta == INVALID_HANDLE)
      return INIT_FAILED;
   trade.SetExpertMagicNumber(Magico);
   return INIT_SUCCEEDED;
  }

void OnDeinit(const int reason)
  {
   IndicatorRelease(hRapida);
   IndicatorRelease(hLenta);
  }

void OnTick()
  {
   datetime vela = iTime(_Symbol, _Period, 0);
   if(vela == ultimaVela)
      return;               // solo actúa al abrir una vela nueva
   ultimaVela = vela;

   double r[2], l[2];
   if(CopyBuffer(hRapida, 0, 1, 2, r) != 2 || CopyBuffer(hLenta, 0, 1, 2, l) != 2)
      return;               // r[1] = vela 1 (última cerrada), r[0] = vela 2
   bool cruceArriba = r[0] <= l[0] && r[1] > l[1];
   bool cruceAbajo  = r[0] >= l[0] && r[1] < l[1];
   if(!cruceArriba && !cruceAbajo)
      return;

   if(PositionSelect(_Symbol))
      trade.PositionClose(_Symbol);
   if(cruceArriba)
      trade.Buy(Lotes, _Symbol);
   else
      trade.Sell(Lotes, _Symbol);
  }

double OnTester()
  {
   QL_ExportarOperaciones();
   return 0.0;
  }
