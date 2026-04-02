import os
from typing import Optional, List, Dict, Any
from PySide6.QtWidgets import (
    QMainWindow,
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QFrame,
    QGridLayout,
    QMessageBox,
    QPushButton,
    QSizePolicy,
    QListWidget,
    QListWidgetItem,
    QAbstractItemView,
)
from PySide6.QtCore import Qt, Slot
from PySide6.QtGui import QPixmap, QFont

from app.services.window_manager import WindowManager
from app.services.game_observer import GameObserver
from app.services.data_manager import DataManager
from app.services.bot_worker import BotWorker
from app.core.schemas import GameResult
from app.core.config import resource_path


class MiniStatCard(QFrame):
    """
    A unified, borderless card for displaying statistics.
    Used for the 2x5 grid and the dedicated HOT card.
    """

    def __init__(self, is_hot: bool = False) -> None:
        super().__init__()
        self.is_hot = is_hot

        # Design choice: No harsh borders, subtle background contrast
        bg_color = "#2a1b15" if is_hot else "#1e1e1e"
        self.setStyleSheet(f"""
            QFrame {{ background-color: {bg_color}; border-radius: 6px; }}
        """)

        layout = QVBoxLayout(self)
        layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.setContentsMargins(5, 8, 5, 8)
        layout.setSpacing(4)

        # 1. Title / Name (Only for HOT or empty placeholder)
        self.lbl_title = QLabel("🔥 MATCH" if is_hot else "")
        self.lbl_title.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
        self.lbl_title.setStyleSheet("color: #ffb86c;")
        self.lbl_title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        if is_hot:
            layout.addWidget(self.lbl_title)

        # 2. Icon
        self.lbl_icon = QLabel()
        self.lbl_icon.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self.lbl_icon)

        # 3. Percent
        self.lbl_pct = QLabel("0.0%")
        self.lbl_pct.setFont(QFont("Segoe UI", 11, QFont.Weight.Bold))
        pct_color = "#ffb86c" if is_hot else "#8be9fd"
        self.lbl_pct.setStyleSheet(f"color: {pct_color};")
        self.lbl_pct.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self.lbl_pct)

        # 4. Count
        self.lbl_cnt = QLabel("0")
        self.lbl_cnt.setFont(QFont("Segoe UI", 9, QFont.Weight.Medium))
        self.lbl_cnt.setStyleSheet("color: #6272a4;")
        self.lbl_cnt.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self.lbl_cnt)

    def update_data(self, item_name: str, count: int, percentage: float) -> None:
        """Updates the card safely without recreating UI elements."""
        if not self.is_hot and item_name:
            icon_path = resource_path(
                os.path.join("assets", "items", "ui_icons", f"{item_name}.png")
            )
            if os.path.exists(icon_path):
                pm = QPixmap(icon_path).scaled(
                    32,
                    32,
                    Qt.AspectRatioMode.KeepAspectRatio,
                    Qt.TransformationMode.SmoothTransformation,
                )
                self.lbl_icon.setPixmap(pm)
        elif self.is_hot:
            self.lbl_icon.hide()  # Hot card uses title instead of item icon

        self.lbl_cnt.setText(str(count))
        self.lbl_pct.setText(f"{percentage:.1f}%")
        self.show()

    def clear_data(self) -> None:
        """Hides the card if there is no data for this grid cell."""
        self.hide()


class StatsSection(QWidget):
    """
    Combines the 2x5 Grid and the HOT Card into one cohesive section.
    Pre-creates cards for strict Pylance safety and optimal performance.
    """

    def __init__(self, title: str) -> None:
        super().__init__()
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(8)

        # Header
        self.lbl_title = QLabel(title)
        self.lbl_title.setFont(QFont("Segoe UI", 11, QFont.Weight.Bold))
        self.lbl_title.setStyleSheet("color: #bd93f9;")
        layout.addWidget(self.lbl_title)

        # Main Data Container
        data_container = QWidget()
        data_layout = QHBoxLayout(data_container)
        data_layout.setContentsMargins(0, 0, 0, 0)
        data_layout.setSpacing(15)

        # --- Left: 2x5 Grid ---
        grid_widget = QWidget()
        self.grid = QGridLayout(grid_widget)
        self.grid.setContentsMargins(0, 0, 0, 0)
        self.grid.setSpacing(8)

        self.cards: List[MiniStatCard] = []
        for i in range(10):
            card = MiniStatCard()
            row, col = divmod(i, 5)
            self.grid.addWidget(card, row, col)
            self.cards.append(card)

        data_layout.addWidget(grid_widget, stretch=8)  # Takes 80% of width

        # --- Right: Dedicated HOT Card ---
        self.hot_card = MiniStatCard(is_hot=True)
        self.hot_card.setSizePolicy(
            QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding
        )
        data_layout.addWidget(self.hot_card, stretch=2)  # Takes 20% of width

        layout.addWidget(data_container)

    def update_data(
        self, data_list: List[Dict[str, Any]], hot_data: Dict[str, Any]
    ) -> None:
        """Updates pre-existing cards with new data."""
        # Update 2x5 Grid
        for i, card in enumerate(self.cards):
            if i < len(data_list):
                item = data_list[i]
                card.update_data(
                    str(item.get("item", "")),
                    int(item.get("count", 0)),
                    float(item.get("percentage", 0.0)),
                )
            else:
                card.clear_data()

        # Update Hot Card
        self.hot_card.update_data(
            "", int(hot_data.get("count", 0)), float(hot_data.get("percentage", 0.0))
        )


class RareLogItemWidget(QWidget):
    """'Hot ➔ Result' akışını görselleştiren net ve analitik log satırı."""

    def __init__(
        self, round_num: int, time_str: str, hot_item_name: str, result_item_name: str
    ) -> None:
        super().__init__()
        self.setMinimumHeight(35)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(5, 4, 15, 4)
        layout.setSpacing(8)  # İkonlar ve ok arasına nefes payı

        # 1. Round Number
        lbl_round = QLabel(f"#{round_num}")
        lbl_round.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
        lbl_round.setStyleSheet("color: #6272a4;")
        layout.addWidget(lbl_round)

        # 2. Time
        lbl_time = QLabel(time_str)
        lbl_time.setFont(QFont("Segoe UI", 9))
        lbl_time.setStyleSheet("color: #f8f8f2;")
        layout.addWidget(lbl_time)

        layout.addStretch()  # İkonları sağa yaslamak için boşluk ekle

        # 3. Hot Item Icon (Sol İkon)
        lbl_hot = self._build_icon(hot_item_name, size=20)
        layout.addWidget(lbl_hot)

        # 4. Arrow (Akış Yönü)
        lbl_arrow = QLabel("➔")
        lbl_arrow.setFont(QFont("Segoe UI", 10, QFont.Weight.Bold))
        lbl_arrow.setStyleSheet("color: #6272a4;")
        layout.addWidget(lbl_arrow)

        # 5. Result Item Icon (Pizza veya Salad - Sağ İkon)
        # Result ikonunu ufak bir arkaplanla vurguluyoruz ki odak o olsun
        lbl_res = self._build_icon(result_item_name, size=22, highlight=True)
        layout.addWidget(lbl_res)

    def _build_icon(self, item_name: str, size: int, highlight: bool = False) -> QLabel:
        """İkon oluşturma işlemini tek merkezden, temiz şekilde yapar."""
        lbl = QLabel()
        lbl.setFixedSize(size + 4, size + 4)
        lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)

        if highlight:
            lbl.setStyleSheet("background-color: #2a2a2a; border-radius: 4px;")

        icon_path = resource_path(
            os.path.join("assets", "items", "ui_icons", f"{item_name.lower()}.png")
        )
        if os.path.exists(icon_path):
            pm = QPixmap(icon_path).scaled(
                size,
                size,
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation,
            )
            lbl.setPixmap(pm)
        else:
            lbl.setText(item_name[:1].upper())  # İkon yoksa sadece baş harfi yaz
            lbl.setStyleSheet("color: #ffb86c; font-size: 10px; font-weight: bold;")

        return lbl


class RareTrackerCard(QFrame):
    """
    Sol paneli yatayda %50-%50 dolduran, esnek ve kaydırılabilir geçmiş listesi.
    Pizza ve Salad için özel log tablosu işlevi görür.
    """

    def __init__(self, item_name: str) -> None:
        super().__init__()
        self.setStyleSheet("""
            QFrame { 
                background-color: #1a1a1a; 
                border-radius: 8px;
                border: none;
            }
            QListWidget {
                background-color: transparent;
                border: none;
                outline: none;
                color: #f8f8f2;
            }
            QListWidget::item {
                padding: 4px;
                border-bottom: 1px solid #2a2a2a;
            }
            QListWidget::item:selected {
                background-color: transparent;
            }
        """)
        # Yüksekliği serbest bırakıyoruz, en az 150px olsun diyoruz.
        self.setMinimumHeight(150)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(8, 8, 8, 8)
        layout.setSpacing(4)

        # 1. Başlık ve İkon (Yan Yana)
        header_layout = QHBoxLayout()
        header_layout.setContentsMargins(0, 0, 0, 5)

        self.lbl_icon = QLabel()
        icon_path = resource_path(
            os.path.join("assets", "items", "ui_icons", f"{item_name}.png")
        )
        if os.path.exists(icon_path):
            pm = QPixmap(icon_path).scaled(
                24,
                24,
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation,
            )
            self.lbl_icon.setPixmap(pm)

        self.lbl_title = QLabel(f"{item_name.upper()} LOG")
        self.lbl_title.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
        self.lbl_title.setStyleSheet("color: #6272a4;")

        header_layout.addWidget(self.lbl_icon)
        header_layout.addWidget(self.lbl_title)
        header_layout.addStretch()
        layout.addLayout(header_layout)

        # 2. Geçmiş Listesi (QListWidget)
        self.list_widget = QListWidget()
        self.list_widget.setSelectionMode(QAbstractItemView.SelectionMode.NoSelection)
        self.list_widget.setVerticalScrollBarPolicy(
            Qt.ScrollBarPolicy.ScrollBarAlwaysOff
        )  # Çirkin barı gizle
        self.list_widget.setHorizontalScrollBarPolicy(
            Qt.ScrollBarPolicy.ScrollBarAlwaysOff
        )
        self.list_widget.setFont(QFont("Segoe UI", 10))
        layout.addWidget(self.list_widget)

    def update_log(self, history_data: List[Dict[str, Any]], item_name: str) -> None:
        """DataManager'dan gelen liste verisini 'Hot ➔ Result' akışıyla arayüze basar."""
        self.list_widget.clear()

        if not history_data:
            item = QListWidgetItem("NOT SEEN YET")
            item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            item.setForeground(Qt.GlobalColor.gray)
            self.list_widget.addItem(item)
            return

        from PySide6.QtCore import QSize

        # En yenisi en üstte olacak şekilde listele
        for record in history_data:
            rnd = record.get("round", "?")
            time_str = record.get("time", "Unknown")
            hot = record.get("hot_item", "Unknown")

            # Özel görsel satırı oluştur (Artık item_name de gönderiyoruz)
            custom_widget = RareLogItemWidget(rnd, time_str, hot, item_name)

            # Listeye eklenecek boş taşıyıcı elemanı oluştur
            list_item = QListWidgetItem(self.list_widget)
            list_item.setSizeHint(
                QSize(0, 38)
            )  # Yüksekliği ikonları ezmeyecek şekilde 38 yaptık

            # Görsel satırı taşıyıcının içine yerleştir
            self.list_widget.setItemWidget(list_item, custom_widget)


class PredictionCard(QFrame):
    """UI Component representing a single prediction card."""

    def __init__(
        self, item_name: str, percentage: float, count: int, icon_path: str
    ) -> None:
        super().__init__()
        self.setFixedSize(85, 110)
        self.setStyleSheet("background-color: #1e1e1e; border-radius: 8px;")
        layout = QVBoxLayout(self)
        layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.setContentsMargins(5, 5, 5, 5)

        img_label = QLabel()
        if os.path.exists(icon_path):
            pixmap = QPixmap(icon_path).scaled(
                38,
                38,
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation,
            )
            img_label.setPixmap(pixmap)
        img_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(img_label)

        pct_label = QLabel(f"%{percentage:.1f}")
        pct_label.setFont(QFont("Segoe UI", 11, QFont.Weight.Bold))
        pct_label.setStyleSheet("color: #50fa7b;")
        pct_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(pct_label)

        cnt_label = QLabel(f"{count}x")
        cnt_label.setFont(QFont("Segoe UI", 9, QFont.Weight.Medium))
        cnt_label.setStyleSheet("color: #6272a4;")
        cnt_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(cnt_label)


class MainWindow(QMainWindow):
    """
    Main Dashboard Window for the Greedy Cat Tracker.
    Dimensions: 1000x800. Symmetric, borderless, and modern.
    """

    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("Xena Predictor Pro - Dashboard")
        self.setFixedSize(1100, 800)
        self.setStyleSheet("QMainWindow { background-color: #121212; }")

        self.wm = WindowManager()
        self.dm = DataManager()
        self.go = GameObserver(self.wm, self.dm)
        self.worker: Optional[BotWorker] = None

        self.history_icons: List[str] = []
        self.is_running: bool = False
        self.current_hot_item: str = "Unknown"

        self.main_layout: QVBoxLayout
        self.btn_toggle: QPushButton
        self.lbl_hot_title: QLabel
        self.lbl_hot_icon: QLabel
        self.prediction_grid: QGridLayout
        self.history_layout: QHBoxLayout

        self.section_global: StatsSection
        self.section_session: StatsSection

        self.badge_pizza: RareTrackerCard
        self.badge_salad: RareTrackerCard
        self.lbl_best_winner: QLabel
        self.lbl_best_hot: QLabel

        self._setup_ui()
        self._load_initial_history()

    def _setup_ui(self) -> None:
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        self.main_layout = QVBoxLayout(central_widget)
        self.main_layout.setContentsMargins(20, 20, 20, 15)
        self.main_layout.setSpacing(20)

        # --- TOP BAR ---
        top_bar = QHBoxLayout()
        title_lbl = QLabel("GREEDY CAT LIVE TRACKER")
        title_lbl.setFont(QFont("Segoe UI", 16, QFont.Weight.Bold))
        title_lbl.setStyleSheet("color: #f8f8f2; letter-spacing: 1px;")

        self.btn_toggle = QPushButton("START TRACKING")
        self.btn_toggle.setFixedSize(150, 36)
        self.btn_toggle.setFont(QFont("Segoe UI", 10, QFont.Weight.Bold))
        self.btn_toggle.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_toggle.clicked.connect(self.toggle_bot)
        self._update_button_style()

        top_bar.addWidget(title_lbl)
        top_bar.addStretch()
        top_bar.addWidget(self.btn_toggle)
        self.main_layout.addLayout(top_bar)

        # --- MAIN CONTENT SPLIT ---
        content_layout = QHBoxLayout()
        content_layout.setSpacing(25)

        # ================= LEFT PANEL (Live) =================
        left_panel = QVBoxLayout()
        left_panel.setSpacing(15)

        # 1. Active Hot Item
        hot_container = QFrame()
        hot_container.setStyleSheet("background-color: #1a1a1a; border-radius: 10px;")
        hot_layout = QVBoxLayout(hot_container)

        self.lbl_hot_title = QLabel("SYSTEM IDLE")
        self.lbl_hot_title.setFont(QFont("Segoe UI", 13, QFont.Weight.Bold))
        self.lbl_hot_title.setStyleSheet("color: #ffb86c;")
        self.lbl_hot_title.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.lbl_hot_icon = QLabel()
        self.lbl_hot_icon.setAlignment(Qt.AlignmentFlag.AlignCenter)

        hot_layout.addWidget(self.lbl_hot_title)
        hot_layout.addWidget(self.lbl_hot_icon)
        left_panel.addWidget(hot_container, 3)

        # 2. Prediction Grid
        pred_title = QLabel("IF CURRENT HOT WINS, EXPECT:")
        pred_title.setFont(QFont("Segoe UI", 10, QFont.Weight.Bold))
        pred_title.setStyleSheet("color: #8be9fd;")
        pred_title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        left_panel.addWidget(pred_title)

        grid_widget = QWidget()
        self.prediction_grid = QGridLayout(grid_widget)
        self.prediction_grid.setSpacing(10)
        self.prediction_grid.setAlignment(
            Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignHCenter
        )
        left_panel.addWidget(grid_widget, 5)

        # --- SECTION 3: RARE TRACKER (HORIZONTAL 50/50 SPLIT) ---
        rare_section_container = QWidget()
        rare_main_vbox = QVBoxLayout(rare_section_container)
        rare_main_vbox.setContentsMargins(0, 5, 0, 0)
        rare_main_vbox.setSpacing(8)

        rare_title = QLabel("RARE TRACKER")
        rare_title.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
        rare_title.setStyleSheet("color: #6272a4; letter-spacing: 1px;")
        rare_title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        rare_main_vbox.addWidget(rare_title)

        # Kartları yan yana tam yayacak olan yatay layout
        cards_hbox = QHBoxLayout()
        cards_hbox.setContentsMargins(0, 0, 0, 0)
        cards_hbox.setSpacing(10)  # İki kart arasındaki boşluk

        self.badge_pizza = RareTrackerCard("pizza")
        self.badge_salad = RareTrackerCard("salad")

        # Stretch=1 vererek her ikisinin de %50 yer kaplamasını sağlıyoruz
        cards_hbox.addWidget(self.badge_pizza, stretch=1)
        cards_hbox.addWidget(self.badge_salad, stretch=1)

        rare_main_vbox.addLayout(cards_hbox)

        # Sol panele ekle (Dikeyde fazla yer çalmaması için stretch düşük tutulur)
        left_panel.addWidget(rare_section_container, 4)

        # ================= RIGHT PANEL (Stats) =================
        right_panel = QVBoxLayout()
        right_panel.setSpacing(20)

        # 1. 2x5 Sections
        self.section_global = StatsSection("GLOBAL STATISTICS (ALL TIME)")
        self.section_session = StatsSection("CURRENT SESSION")

        right_panel.addWidget(self.section_global, 4)
        right_panel.addWidget(self.section_session, 4)

        # 2. Best Performers Banner
        best_frame = QFrame()
        best_frame.setFixedHeight(60)
        best_frame.setStyleSheet("background-color: #1a1a1a; border-radius: 8px;")
        best_layout = QHBoxLayout(best_frame)
        best_layout.setContentsMargins(20, 0, 20, 0)

        self.lbl_best_winner = QLabel("🏆 Best Winner: N/A")
        self.lbl_best_winner.setFont(QFont("Segoe UI", 12, QFont.Weight.Bold))
        self.lbl_best_winner.setStyleSheet("color: #8be9fd;")

        self.lbl_best_hot = QLabel("🔥 Best Hot: N/A")
        self.lbl_best_hot.setFont(QFont("Segoe UI", 12, QFont.Weight.Bold))
        self.lbl_best_hot.setStyleSheet("color: #ffb86c;")

        best_layout.addWidget(
            self.lbl_best_winner, alignment=Qt.AlignmentFlag.AlignLeft
        )
        best_layout.addStretch()
        best_layout.addWidget(self.lbl_best_hot, alignment=Qt.AlignmentFlag.AlignRight)

        right_panel.addWidget(best_frame, 1)

        # Add to main layout (Left ~35%, Right ~65%)
        content_layout.addLayout(left_panel, 35)
        content_layout.addLayout(right_panel, 65)
        self.main_layout.addLayout(content_layout)

        # --- BOTTOM BAR: TIMELINE ---
        history_frame = QFrame()
        history_frame.setFixedHeight(85)
        history_frame.setStyleSheet("background-color: #1a1a1a; border-radius: 10px;")
        h_layout = QHBoxLayout(history_frame)
        h_layout.setContentsMargins(15, 10, 15, 10)

        lbl_history_title = QLabel("Timeline:")
        lbl_history_title.setFont(QFont("Segoe UI", 11, QFont.Weight.Bold))
        lbl_history_title.setStyleSheet("color: #6272a4;")
        h_layout.addWidget(lbl_history_title)

        self.history_layout = QHBoxLayout()
        self.history_layout.setSpacing(12)
        self.history_layout.setAlignment(Qt.AlignmentFlag.AlignLeft)
        h_layout.addLayout(self.history_layout)
        h_layout.addStretch()

        self.main_layout.addWidget(history_frame)

    def _update_button_style(self) -> None:
        if self.is_running:
            self.btn_toggle.setText("STOP TRACKING")
            self.btn_toggle.setStyleSheet(
                "background-color: #ff5555; color: white; border-radius: 6px;"
            )
        else:
            self.btn_toggle.setText("START TRACKING")
            self.btn_toggle.setStyleSheet(
                "background-color: #50fa7b; color: #121212; border-radius: 6px;"
            )

    def toggle_bot(self) -> None:
        if not self.is_running:
            res = self.wm.get_emulator_window()
            if not res.get("success"):
                QMessageBox.critical(self, "Error", str(res.get("msg")))
                return

            self.worker = BotWorker(self.go, self.wm)
            self.worker.hot_detected.connect(self.on_hot_detected)
            self.worker.result_detected.connect(self.on_result_detected)
            self.worker.start()

            self.is_running = True
            self.lbl_hot_title.setText("SCANNING ACTIVE...")
        else:
            if self.worker:
                self.worker.stop()
                self.worker.wait()
                self.worker = None

            self.is_running = False
            self.lbl_hot_title.setText("SYSTEM IDLE")
            self.lbl_hot_icon.clear()
            self._clear_layout(self.prediction_grid)

        self._update_button_style()

    def _load_initial_history(self) -> None:
        last_winners = self.dm.get_last_results(16)
        for winner in reversed(last_winners):
            icon_path = resource_path(
                os.path.join("assets", "items", "ui_icons", f"{winner}.png")
            )
            if os.path.exists(icon_path):
                self.history_icons.append(icon_path)
        self._update_history_ui()

        # Yeni Hali:
        pizza_history = self.dm.get_item_history("pizza")
        salad_history = self.dm.get_item_history("salad")

        self.badge_pizza.update_log(pizza_history, "pizza")
        self.badge_salad.update_log(salad_history, "salad")

        self._refresh_statistics()

    def _refresh_statistics(self) -> None:
        if hasattr(self.dm, "get_global_stats"):
            g_total, g_list, g_hot = self.dm.get_global_stats()
            self.section_global.lbl_title.setText(
                f"GLOBAL STATISTICS (Total: {g_total})"
            )
            self.section_global.update_data(g_list, g_hot)

        if hasattr(self.dm, "get_session_stats"):
            s_total, s_list, s_hot = self.dm.get_session_stats()
            self.section_session.lbl_title.setText(
                f"CURRENT SESSION (Total: {s_total})"
            )
            self.section_session.update_data(s_list, s_hot)

        if hasattr(self.dm, "get_best_performers"):
            best_win, best_hot = self.dm.get_best_performers()
            self.lbl_best_winner.setText(f"🏆 Best Winner: {best_win}")
            self.lbl_best_hot.setText(f"🔥 Best Hot: {best_hot}")

    def _clear_layout(self, layout: Any) -> None:
        if layout is not None:
            while layout.count():
                child = layout.takeAt(0)
                if child is not None:
                    widget = child.widget()
                    if widget is not None:
                        widget.deleteLater()

    @Slot(str)
    def on_hot_detected(self, item_name: str) -> None:
        clean_name = item_name.lower()
        self.current_hot_item = clean_name
        self.lbl_hot_title.setText(f"ACTIVE HOT: {item_name.upper()}")

        icon_path = resource_path(
            os.path.join("assets", "items", "ui_icons", f"{clean_name}.png")
        )
        if os.path.exists(icon_path):
            pm = QPixmap(icon_path).scaled(
                80,
                80,
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation,
            )
            self.lbl_hot_icon.setPixmap(pm)

        self._update_prediction_grid(clean_name)

    def _update_prediction_grid(self, hot_item: str) -> None:
        """
        Canlı tahmin panelini 2x5 grid yapısında (10 item) günceller.
        Pylance strict kurallarına %100 uyumludur.
        """
        # 1. Mevcut layout'u temizle (Type Safe)
        while self.prediction_grid.count():
            child = self.prediction_grid.takeAt(0)
            if child is not None:
                widget = child.widget()
                if widget is not None:
                    widget.deleteLater()

        # 2. DataManager üzerinden olasılık matrisini çek
        get_matrix_func = getattr(self.dm, "get_probability_matrix", lambda: {})
        matrix = get_matrix_func()

        # 3. Eğer tespit edilen Hot Item veritabanında varsa 2x5 yapısını kur
        if hot_item in matrix:
            # Tüm item detaylarını al (Gerekirse [:10] ile sınırla)
            details: List[Dict[str, Any]] = matrix[hot_item].get("details", [])

            for idx, stat in enumerate(details[:10]):
                # 2x5 yapı için: divmod(index, sütun_sayısı)
                row, col = divmod(idx, 5)

                name = str(stat.get("item", ""))
                percentage = float(stat.get("percentage", 0.0))
                count = int(stat.get("count", 0))

                icon_path = resource_path(
                    os.path.join("assets", "items", "ui_icons", f"{name}.png")
                )

                # Yeni tahmin kartını oluştur ve gride ekle
                card = PredictionCard(name, percentage, count, icon_path)
                self.prediction_grid.addWidget(card, row, col)

    @Slot(object)
    def on_result_detected(self, result: GameResult) -> None:
        winner = str(result.winner_item).replace("res_", "").lower()
        icon_path = resource_path(
            os.path.join("assets", "items", "ui_icons", f"{winner}.png")
        )

        try:
            current_time = (
                result.timestamp.split(" ")[1]
                if " " in result.timestamp
                else result.timestamp
            )
        except Exception:
            from datetime import datetime

            current_time = datetime.now().strftime("%H:%M:%S")

        # Eski Hali:
        # self.badge_pizza.update_log(pizza_history)

        # Yeni Hali:
        if winner == "pizza":
            pizza_history = self.dm.get_item_history("pizza")
            self.badge_pizza.update_log(pizza_history, "pizza")
        elif winner == "salad":
            salad_history = self.dm.get_item_history("salad")
            self.badge_salad.update_log(salad_history, "salad")

        self.history_icons.insert(0, icon_path)
        if len(self.history_icons) > 16:
            self.history_icons.pop()

        self._update_history_ui()
        self.lbl_hot_title.setText("WAITING FOR NEXT...")
        self._refresh_statistics()

    def _update_history_ui(self) -> None:
        """Pylance strict: Clears cleanly and draws perfect square history boxes."""
        while self.history_layout.count():
            child = self.history_layout.takeAt(0)
            if child is not None:
                widget = child.widget()
                if widget is not None:
                    widget.deleteLater()

        for path in self.history_icons:
            lbl = QLabel()
            lbl.setFixedSize(50, 50)
            lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
            lbl.setStyleSheet("border-radius: 8px; background-color: #252525;")

            if os.path.exists(path):
                pm = QPixmap(path).scaled(
                    34,
                    34,
                    Qt.AspectRatioMode.KeepAspectRatio,
                    Qt.TransformationMode.SmoothTransformation,
                )
                lbl.setPixmap(pm)
            self.history_layout.addWidget(lbl)

    def closeEvent(self, event: Any) -> None:
        if self.worker and self.worker.isRunning():
            self.worker.stop()
            self.worker.wait()
        event.accept()


# Son
