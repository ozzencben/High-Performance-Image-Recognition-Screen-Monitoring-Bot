import time
from typing import Optional, Any
from PySide6.QtCore import QThread, Signal


class BotWorker(QThread):
    """
    Background worker thread for continuous screen monitoring.
    Emits signals when specific game events occur to prevent GUI freezing.
    """

    # Signals for UI/Terminal communication
    hot_detected = Signal(str)
    result_detected = Signal(object)
    status_changed = Signal(str)
    error_occurred = Signal(str)

    def __init__(
        self, game_observer: Any, window_manager: Any, parent: Optional[Any] = None
    ) -> None:
        super().__init__(parent)
        self.go = game_observer
        self.wm = window_manager
        self._is_running: bool = True
        self._last_hot_item: Optional[str] = (
            None  # To prevent spamming the same hot item
        )

    def run(self) -> None:
        """Main loop executed in the background thread."""
        self.status_changed.emit("Sistem Aktif: Oyun İzleniyor...")

        while self._is_running:
            try:
                frame = self.wm.capture_snapshot()
                if frame is None:
                    time.sleep(0.5)
                    continue

                # Run the core detection logic (100% preserved)
                result = self.go.tour_tracking(frame)

                # --- SIGNAL EMISSIONS ---

                # 1. Hot Item Detection Signal
                # Eğer yeni bir hot item bulunduysa ve bu daha önce emit edilmediyse:
                current_hot = getattr(self.go, "current_hot_item", None)
                if current_hot and current_hot != self._last_hot_item:
                    self._last_hot_item = current_hot
                    self.hot_detected.emit(current_hot)

                # 2. Result Detection Signal
                # Eğer tur bittiyse ve GameResult objesi döndüyse:
                if result:
                    self.result_detected.emit(result)
                    self._last_hot_item = None  # Reset for the next round

                # Döngü hızı (Orijinal kodundaki 0.2 saniye korundu)
                time.sleep(0.2)

            except Exception as e:
                self.error_occurred.emit(f"Döngü hatası: {str(e)}")
                time.sleep(1)  # Prevent rapid failure loops

    def stop(self) -> None:
        """Safely stops the worker thread."""
        self._is_running = False
        self.status_changed.emit("Sistem Durduruldu.")
