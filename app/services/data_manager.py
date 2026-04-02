import pandas as pd
import os
from datetime import datetime, timedelta
from typing import Dict, List, Any, Tuple
from app.core.schemas import GameResult
from app.core.file_settings import file_settings


class DataManager:
    def __init__(self) -> None:
        self.logs_dir = file_settings.LOGS_DIR
        self.retention_days = 7
        self._ensure_logs_dir()
        self._cleanup_old_logs()

        # Session cache for memory-efficient session tracking
        self._session_start_time = datetime.now()
        self._session_records: List[Dict[str, Any]] = []

    def _ensure_logs_dir(self) -> None:
        """Log klasörünün varlığını kontrol eder, yoksa oluşturur."""
        if not os.path.exists(self.logs_dir):
            os.makedirs(self.logs_dir)

    def _cleanup_old_logs(self) -> None:
        """7 günden eski log dosyalarını otomatik olarak siler."""
        now = datetime.now()
        cutoff_date = now - timedelta(days=self.retention_days)

        try:
            for filename in os.listdir(self.logs_dir):
                if not filename.endswith("_results.csv"):
                    continue

                date_str = filename.split("_")[0]
                try:
                    file_date = datetime.strptime(date_str, "%Y-%m-%d")
                    if file_date < cutoff_date:
                        file_path = os.path.join(self.logs_dir, filename)
                        os.remove(file_path)
                except ValueError:
                    continue
        except Exception as e:
            print(f"Log temizleme hatası: {e}")

    def save_result(self, result: GameResult) -> None:
        """Oyun sonucunu günlük CSV dosyasına ve Session belleğine kaydeder."""
        today_str = datetime.now().strftime("%Y-%m-%d")
        file_name = f"{today_str}_results.csv"
        file_path = os.path.join(self.logs_dir, file_name)

        time_str = datetime.now().strftime("%H:%M:%S")

        hot_item_str = (
            result.hot_item.replace("res_", "") if result.hot_item else "Unknown"
        )
        winner_item_str = (
            result.winner_item.replace("res_", "") if result.winner_item else "Unknown"
        )

        match_status = "✅ MATCH" if result.is_match else "❌ NO MATCH"
        print(
            f"📂 [SAVED] {time_str} | {hot_item_str} -> {winner_item_str} ({match_status})"
        )

        record = {
            "Time": time_str,
            "Hot_Item": result.hot_item,
            "Winner_Item": result.winner_item,
            "Is_Match": result.is_match,
        }

        # Save to File
        df = pd.DataFrame([record])
        if not os.path.exists(file_path):
            df.to_csv(file_path, index=False, mode="w")
        else:
            df.to_csv(file_path, index=False, mode="a", header=False)

        # Save to Session Memory
        self._session_records.append(record)

    def _get_all_historical_data(self) -> pd.DataFrame:
        """Tüm log dosyalarını okuyup tek bir DataFrame döndürür (Yardımcı Fonksiyon)."""
        all_dfs = []
        for filename in os.listdir(self.logs_dir):
            if filename.endswith("_results.csv"):
                file_path = os.path.join(self.logs_dir, filename)
                try:
                    df = pd.read_csv(file_path)
                    all_dfs.append(df)
                except Exception:
                    continue

        if not all_dfs:
            return pd.DataFrame()
        return pd.concat(all_dfs, ignore_index=True)

    def get_probability_matrix(self) -> Dict[str, Any]:
        """
        Kayıtlı logları okuyarak, 'Hot Item -> En Çok Çıkan Sonuçlar' matrisini hesaplar.
        """
        combined_df = self._get_all_historical_data()
        
        if combined_df.empty or "Hot_Item" not in combined_df.columns or "Winner_Item" not in combined_df.columns:
            return {}

        matrix: Dict[str, Any] = {}
        grouped = combined_df.groupby("Hot_Item")

        for hot_item, group in grouped:
            hot_item_str = str(hot_item).replace("res_", "").lower()
            if hot_item_str == "unknown" or not hot_item_str:
                continue

            total_cases = len(group)
            winner_counts = group["Winner_Item"].value_counts()

            details: List[Dict[str, Any]] = []
            top_prediction = None

            for winner, count in winner_counts.items():
                winner_str = str(winner).lower().replace("res_", "")
                percentage = (count / total_cases) * 100

                stat_detail = {
                    "item": winner_str,
                    "count": int(count),
                    "percentage": round(percentage, 1),
                }
                details.append(stat_detail)

                if top_prediction is None:
                    top_prediction = stat_detail

            matrix[hot_item_str] = {
                "total_occurrences": total_cases,
                "top_prediction": top_prediction,
                "details": details,
            }

        return matrix

    # =========================================================================
    # YENİ EKLENEN FONKSİYONLAR (Dashboard İçin Pylance Uyumlu İstatistikler)
    # =========================================================================

    def _calculate_stats_for_dataframe(self, df: pd.DataFrame) -> Tuple[int, List[Dict[str, Any]], Dict[str, Any]]:
        """Verilen DataFrame üzerinden standart Pylance uyumlu istatistik tuple'ı döndürür."""
        if df.empty or "Winner_Item" not in df.columns or "Hot_Item" not in df.columns:
            return 0, [], {"count": 0, "percentage": 0.0}

        total_rounds = len(df)
        
        # 1. Winner İstatistikleri
        winner_counts = df["Winner_Item"].value_counts()
        winner_stats: List[Dict[str, Any]] = []
        
        for item, count in winner_counts.items():
            clean_item = str(item).replace("res_", "").lower()
            if clean_item == "unknown": continue
            
            winner_stats.append({
                "item": clean_item,
                "count": int(count),
                "percentage": round((count / total_rounds) * 100, 1)
            })

        # 2. Hot İstatistikleri (Overall "Hot" Olma Sıklığı)
        hot_counts = df["Hot_Item"].value_counts()
        hot_data_dict: Dict[str, Any] = {"count": 0, "percentage": 0.0}
        
        if not hot_counts.empty:
            # En çok hot seçilen itemin count'unu genel hot özeti olarak verebiliriz
            # veya dashboard tasarımı için "Oyunun ne kadarı HOT kazandı" istiyorsan:
            match_count = int(df["Is_Match"].sum()) if "Is_Match" in df.columns else 0
            hot_data_dict = {
                "count": match_count,
                "percentage": round((match_count / total_rounds) * 100, 1) if total_rounds > 0 else 0.0
            }

        return total_rounds, winner_stats, hot_data_dict

    def get_global_stats(self) -> Tuple[int, List[Dict[str, Any]], Dict[str, Any]]:
        """Tüm zamanların istatistiklerini (Global) döndürür."""
        df = self._get_all_historical_data()
        return self._calculate_stats_for_dataframe(df)

    def get_session_stats(self) -> Tuple[int, List[Dict[str, Any]], Dict[str, Any]]:
        """Sadece program açıkken (Session) oluşan istatistikleri döndürür."""
        df = pd.DataFrame(self._session_records)
        return self._calculate_stats_for_dataframe(df)

    def get_best_performers(self) -> Tuple[str, str]:
        """(En Çok Kazanan, En Çok Hot Seçilen) item isimlerini döndürür."""
        df = self._get_all_historical_data()
        if df.empty:
            return ("N/A", "N/A")

        best_winner = "N/A"
        best_hot = "N/A"

        if "Winner_Item" in df.columns and not df["Winner_Item"].empty:
            top_w = df["Winner_Item"].value_counts().idxmax()
            best_winner = str(top_w).replace("res_", "").capitalize()

        if "Hot_Item" in df.columns and not df["Hot_Item"].empty:
            top_h = df["Hot_Item"].value_counts().idxmax()
            best_hot = str(top_h).replace("res_", "").capitalize()

        return best_winner, best_hot

    # =========================================================================

    def get_last_results(self, limit: int = 10) -> List[str]:
        """
        En son kaydedilen log dosyasından son N kazananı döndürür.
        Böylece uygulama açıldığında geçmiş dolu başlar.
        """
        files = [f for f in os.listdir(self.logs_dir) if f.endswith("_results.csv")]
        if not files:
            return []

        latest_file = sorted(files, reverse=True)[0]
        file_path = os.path.join(self.logs_dir, latest_file)

        try:
            df = pd.read_csv(file_path)
            if df.empty or "Winner_Item" not in df.columns:
                return []

            last_winners = df.tail(limit)["Winner_Item"].tolist()
            return [str(w).replace("res_", "").lower() for w in last_winners]
        except Exception:
            return []
    
    def get_last_seen_time(self, item_name: str) -> str:
        """
        Tüm geçmiş log dosyalarını tarayarak bir itemin 
        en son ne zaman görüldüğünü bulur. Format: 'HH:MM:SS' veya 'Never'
        """
        files = [f for f in os.listdir(self.logs_dir) if f.endswith("_results.csv")]
        if not files:
            return "Never"
            
        files.sort(reverse=True) 

        for filename in files:
            file_path = os.path.join(self.logs_dir, filename)
            try:
                df = pd.read_csv(file_path)
                if df.empty or "Winner_Item" not in df.columns:
                    continue
                
                mask = df['Winner_Item'].astype(str).str.lower().str.replace("res_", "") == item_name.lower()
                matches = df[mask]
                
                if not matches.empty:
                    last_time = matches.iloc[-1]['Time']
                    return str(last_time)
                    
            except Exception as e:
                print(f"Dosya okuma hatası ({filename}): {e}")
                continue
                
        return "Never"
    
    def get_item_history(self, item_name: str) -> List[Dict[str, Any]]:
        """
        Retrieves the complete history of a specific item (e.g., Pizza or Salad).
        Fulfills the client's request to track every occurrence, including time and round.
        """
        df = self._get_all_historical_data()
        
        if df.empty or "Winner_Item" not in df.columns:
            return []

        # Standardize strings for accurate filtering
        df['Clean_Winner'] = df['Winner_Item'].astype(str).str.lower().str.replace("res_", "")
        target_name = item_name.lower().replace("res_", "")
        
        matches = df[df['Clean_Winner'] == target_name]
        
        history: List[Dict[str, Any]] = []
        
        # We use the DataFrame index as a proxy for the 'Round' number 
        # since all rounds are appended sequentially in the CSV.
        for index, row in matches.iterrows():
            time_str = str(row.get("Time", "Unknown"))
            hot_item = str(row.get("Hot_Item", "Unknown")).replace("res_", "").capitalize()
            
            history.append({
                "round": index + 1,  # 1-based index for display purposes
                "time": time_str,
                "hot_item": hot_item
            })
            
        # Return the history from newest to oldest
        return history[::-1]