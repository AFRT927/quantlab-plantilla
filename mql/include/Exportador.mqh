//+------------------------------------------------------------------+
//| Exportador.mqh — QuantLab                                        |
//| Escribe todas las transacciones del backtest en un CSV, para que |
//| el laboratorio calcule las métricas sin depender del idioma del  |
//| reporte del probador (ADR-0024).                                 |
//|                                                                  |
//| Uso en un EA:                                                    |
//|   #include <QuantLab\Exportador.mqh>                             |
//|   double OnTester() { QL_ExportarOperaciones(); return 0.0; }    |
//| El laboratorio fija QL_RunId en cada corrida (archivo .set).     |
//| Destino: <Common>\Files\QuantLab\<QL_RunId>.csv                  |
//+------------------------------------------------------------------+
#property strict

input string QL_RunId = "manual";   // Identificador de corrida (lo fija QuantLab)

string QL_Entrada(const long e)
  {
   switch((int)e)
     {
      case DEAL_ENTRY_IN:    return "in";
      case DEAL_ENTRY_OUT:   return "out";
      case DEAL_ENTRY_INOUT: return "inout";
      case DEAL_ENTRY_OUT_BY:return "out_by";
     }
   return "otro";
  }

string QL_Tipo(const long t)
  {
   switch((int)t)
     {
      case DEAL_TYPE_BUY:     return "compra";
      case DEAL_TYPE_SELL:    return "venta";
      case DEAL_TYPE_BALANCE: return "balance";
     }
   return "otro";
  }

bool QL_ExportarOperaciones()
  {
   if(!HistorySelect(0, TimeCurrent()))
      return false;
   FolderCreate("QuantLab", FILE_COMMON);
   string nombre = "QuantLab\\" + QL_RunId + ".csv";
   int h = FileOpen(nombre, FILE_WRITE | FILE_CSV | FILE_COMMON | FILE_ANSI, ',');
   if(h == INVALID_HANDLE)
     {
      Print("QuantLab: no se pudo crear ", nombre, " error ", GetLastError());
      return false;
     }
   FileWrite(h, "ticket", "tiempo", "simbolo", "tipo", "entrada", "volumen", "precio",
             "comision", "swap", "beneficio", "comision_fee", "magic", "posicion", "comentario");
   int total = HistoryDealsTotal();
   for(int i = 0; i < total; i++)
     {
      ulong tk = HistoryDealGetTicket(i);
      if(tk == 0)
         continue;
      string comentario = HistoryDealGetString(tk, DEAL_COMMENT);
      StringReplace(comentario, ",", ";");
      FileWrite(h,
                (long)tk,
                TimeToString((datetime)HistoryDealGetInteger(tk, DEAL_TIME), TIME_DATE | TIME_SECONDS),
                HistoryDealGetString(tk, DEAL_SYMBOL),
                QL_Tipo(HistoryDealGetInteger(tk, DEAL_TYPE)),
                QL_Entrada(HistoryDealGetInteger(tk, DEAL_ENTRY)),
                DoubleToString(HistoryDealGetDouble(tk, DEAL_VOLUME), 2),
                DoubleToString(HistoryDealGetDouble(tk, DEAL_PRICE), 8),
                DoubleToString(HistoryDealGetDouble(tk, DEAL_COMMISSION), 2),
                DoubleToString(HistoryDealGetDouble(tk, DEAL_SWAP), 2),
                DoubleToString(HistoryDealGetDouble(tk, DEAL_PROFIT), 2),
                DoubleToString(HistoryDealGetDouble(tk, DEAL_FEE), 2),
                HistoryDealGetInteger(tk, DEAL_MAGIC),
                HistoryDealGetInteger(tk, DEAL_POSITION_ID),
                comentario);
     }
   FileClose(h);
   return true;
  }
