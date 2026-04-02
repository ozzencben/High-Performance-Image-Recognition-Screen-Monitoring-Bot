import cv2
import time
import os
import numpy as np
from typing import Optional, Tuple, Dict, List, Any
from app.core.config import settings, resource_path
from app.core.schemas import GameResult


class GameObserver:
    def __init__(self, window_manager: Any, data_manager: Any) -> None:
        self.wm = window_manager
        self.dm = data_manager

        self.assets_dir = resource_path("assets")
        self.start_path = resource_path(
            os.path.join(self.assets_dir, "start_anchor.png")
        )
        self.result_path = resource_path(
            os.path.join(self.assets_dir, "result_anchor.png")
        )
        self.hot_path = resource_path(
            os.path.join(self.assets_dir, "items", "hot", "hot_label.png")
        )
        self.result_slot_path = resource_path(
            os.path.join(self.assets_dir, "result_slot_anchor.png")
        )

        self.start_temp = cv2.imread(self.start_path)
        self.result_temp = cv2.imread(self.result_path)
        self.hot_temp = cv2.imread(self.hot_path)
        self.result_slot_temp = cv2.imread(self.result_slot_path)

        self.winner_items_dir = resource_path(
            os.path.join(self.assets_dir, "items", "result")
        )
        self.winner_templates: Dict[str, np.ndarray] = {}

        self.start_items_dir = resource_path(
            os.path.join(self.assets_dir, "items", "start")
        )
        self.start_templates: Dict[str, np.ndarray] = {}

        self.current_tour_coords: List[Dict[str, Any]] = []
        self.hot_item_detected = False
        self.current_hot_item: Optional[str] = None
        self.state = "WAITING"
        self.threshold = settings.vision.THRESHOLD

        self._load_winner_templates()
        self._load_start_item_templates()

        if self.start_temp is None or self.result_temp is None:
            print(
                f"[HATA] Temel çapalar ({self.start_path} / {self.result_path}) eksik!"
            )

    def _get_score(
        self, frame: Optional[np.ndarray], template: Optional[np.ndarray]
    ) -> float:
        if template is None or frame is None:
            return 0.0

        temp_h, temp_w = template.shape[:2]
        frame_h, frame_w = frame.shape[:2]
        if temp_h > frame_h or temp_w > frame_w:
            return 0.0

        res = cv2.matchTemplate(frame, template, cv2.TM_CCOEFF_NORMED)
        _, max_val, _, _ = cv2.minMaxLoc(res)
        return float(max_val)

    def _load_start_item_templates(self) -> None:
        if not os.path.exists(self.start_items_dir):
            return
        for filename in os.listdir(self.start_items_dir):
            if filename.lower().endswith(".png"):
                img = cv2.imread(os.path.join(self.start_items_dir, filename))
                if img is not None:
                    self.start_templates[os.path.splitext(filename)[0]] = img

    def _load_winner_templates(self) -> None:
        if not os.path.exists(self.winner_items_dir):
            return
        for filename in os.listdir(self.winner_items_dir):
            if filename.lower().endswith(".png"):
                img = cv2.imread(os.path.join(self.winner_items_dir, filename))
                if img is not None:
                    self.winner_templates[os.path.splitext(filename)[0]] = img
        print(f"[BİLGİ] {len(self.winner_templates)} kazanan şablonu yüklendi.")

    def _update_item_locations(self, frame: np.ndarray) -> None:
        self.current_tour_coords = []
        for name, template in self.start_templates.items():
            res = cv2.matchTemplate(frame, template, cv2.TM_CCOEFF_NORMED)
            _, max_val, _, max_loc = cv2.minMaxLoc(res)

            if max_val >= self.threshold:
                h, w = template.shape[:2]
                center_x = max_loc[0] + w // 2
                center_y = max_loc[1] + h // 2
                self.current_tour_coords.append(
                    {
                        "name": name,
                        "center": (center_x, center_y),
                        "score": float(max_val),
                    }
                )

    def _find_hot_item(self, frame: np.ndarray) -> Tuple[Optional[str], float]:
        if self.hot_temp is None or frame is None or not self.current_tour_coords:
            return None, 0.0

        frame_h, frame_w = frame.shape[:2]
        hot_h, hot_w = self.hot_temp.shape[:2]
        best_hot_match_val = 0.0
        best_hot_global_center = None

        for item in self.current_tour_coords:
            cx, cy = item["center"]
            x1 = max(0, cx - 15)
            y1 = max(0, cy - 60)
            x2 = min(frame_w, cx + 60)
            y2 = min(frame_h, cy + 20)

            if (x2 - x1) < hot_w or (y2 - y1) < hot_h:
                continue

            roi_frame = frame[y1:y2, x1:x2]
            res = cv2.matchTemplate(roi_frame, self.hot_temp, cv2.TM_CCOEFF_NORMED)
            _, max_val, _, max_loc = cv2.minMaxLoc(res)

            if max_val > best_hot_match_val:
                best_hot_match_val = max_val
                best_hot_global_center = (
                    max_loc[0] + x1 + hot_w // 2,
                    max_loc[1] + y1 + hot_h // 2,
                )

        if best_hot_match_val >= 0.60 and best_hot_global_center:
            best_dist = float("inf")
            hot_item_name = None

            for item in self.current_tour_coords:
                item_center = item["center"]
                dist = (
                    (best_hot_global_center[0] - item_center[0]) ** 2
                    + (best_hot_global_center[1] - item_center[1]) ** 2
                ) ** 0.5

                if dist < best_dist:
                    best_dist = dist
                    hot_item_name = item["name"]

            return hot_item_name, float(best_hot_match_val)

        return None, 0.0

    def _get_winner_slot_roi(self, frame: np.ndarray) -> Optional[np.ndarray]:
        if self.result_slot_temp is None or frame is None:
            return None

        res = cv2.matchTemplate(frame, self.result_slot_temp, cv2.TM_CCOEFF_NORMED)
        _, max_val, _, max_loc = cv2.minMaxLoc(res)

        if max_val >= 0.70:
            h, w = self.result_slot_temp.shape[:2]
            frame_h, frame_w = frame.shape[:2]
            x1, y1 = max_loc[0], max_loc[1]
            x2, y2 = x1 + w, y1 + h

            x1, y1 = max(0, x1), max(0, y1)
            x2, y2 = min(frame_w, x2), min(frame_h, y2)

            if x2 <= x1 or y2 <= y1:
                return None

            return frame[y1:y2, x1:x2]
        return None

    def _detect_winner(self, frame: np.ndarray) -> Tuple[Optional[str], float]:
        if frame is None:
            return None, 0.0

        candidates = []
        for name, template in self.winner_templates.items():
            score = self._get_score(frame, template)
            candidates.append((name, score))

        # Skorları yüksekten düşüğe sırala
        candidates.sort(key=lambda x: x[1], reverse=True)

        # --- Diagnostic: Tüm skorları terminale yazdır ---
        print(f"Threshold: {self.threshold * 100:.1f}%")
        for rank, (name, score) in enumerate(candidates, 1):
            status = "✅ PASS" if score >= self.threshold else "❌ FAIL"
            print(f"  {rank}. {name:<15} : {score * 100:.2f}% [{status}]")
        print("------------------------------------------------------\n")
        # --------------------------------------------------

        highest_score = candidates[0][1] if candidates else 0.0

        # En yüksek skor threshold'u geçiyorsa döndür
        if highest_score >= self.threshold:
            return candidates[0][0], float(highest_score)

        return None, float(highest_score)

    def check_compatibility(self) -> bool:
        print("\n🔍 Sistem uyumluluğu stres testi başlatılıyor (Ortalama 3 sn)...")
        best_score = 0.0

        for _ in range(10):
            frame = self.wm.capture_snapshot()
            if frame is not None:
                score = self._get_score(frame, self.start_temp)
                if score > best_score:
                    best_score = score
                if best_score >= 0.80:
                    print(
                        f"✅ Sistem Uyumluluğu Onaylandı! (Skor: %{best_score * 100:.1f})"
                    )
                    return True
            time.sleep(0.3)

        print(
            f"\n[!] KRİTİK UYARI: Sistem uyumluluğu çok düşük (Skor: %{best_score * 100:.1f}). Çözünürlük veya DPI ayarlarınızı kontrol edin.\n"
        )
        return False

    def tour_tracking(self, frame: np.ndarray):
        if frame is None:
            return

        start_score = self._get_score(frame, self.start_temp)
        result_score = self._get_score(frame, self.result_temp)

        if self.state == "WAITING":
            if start_score >= self.threshold:
                self.state = "GAME START"
                self.hot_item_detected = False
                print(f"✅ TUR BAŞLADI (Skor: %{start_score * 100:.1f})")
                self._update_item_locations(frame)

        elif self.state == "GAME START":
            if not self.hot_item_detected:
                hot_name, hot_score = self._find_hot_item(frame)
                if hot_name:
                    print(
                        f"🔥 HOT ITEM TESPİT EDİLDİ: {hot_name.upper()} (Skor: %{hot_score * 100:.1f})"
                    )
                    self.current_hot_item = hot_name
                    self.hot_item_detected = True

            if result_score >= self.threshold:
                self.state = "RESULT SCREEN"
                print(f"🔔 Sonuçlar açıklandı (Skor: %{result_score * 100:.1f})")

                # --- BEKLEME VE TAZE SNAPSHOT ALMA MANTIĞI ---
                time.sleep(0.4)

                fresh_frame = self.wm.capture_snapshot()
                target_analysis_frame = (
                    fresh_frame if fresh_frame is not None else frame
                )

                winner_roi_frame = self._get_winner_slot_roi(target_analysis_frame)

                final_target = (
                    winner_roi_frame
                    if winner_roi_frame is not None
                    else target_analysis_frame
                )

                time.sleep(0.1)

                winner, score = self._detect_winner(final_target)

                clean_winner_name = winner.replace("res_", "").lower() if winner else ""

                if winner:
                    clean_hot_name = (
                        self.current_hot_item.lower() if self.current_hot_item else ""
                    )

                    is_match = clean_hot_name == clean_winner_name

                    print(
                        f"🏆 KAZANAN ITEM: {winner.upper()} (Skor: %{score * 100:.1f})"
                    )

                    result_data = GameResult(
                        hot_item=self.current_hot_item
                        if self.current_hot_item
                        else "Unknown",
                        winner_item=winner,
                        is_match=is_match,
                    )

                    self.dm.save_result(result_data)

                    self.current_hot_item = None
                    self.hot_item_detected = False

                    print("🔄 Yeni tur için bekleniyor...")
                    self.state = "WAITING"

                    return result_data
                else:
                    print(
                        f"❌ Kazanan tespit edilemedi! (En yüksek skor: %{score * 100:.1f})"
                    )

                    print("🔄 Yeni tur için bekleniyor...")
                    self.state = "WAITING"

        return None
