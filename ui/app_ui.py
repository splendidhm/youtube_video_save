"""
애플리케이션 UI 모듈

PyQt5를 사용한 데스크톱 GUI 인터페이스를 제공합니다.
"""

from PyQt5.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QGridLayout,
    QLineEdit, QPushButton, QComboBox, QCheckBox, QProgressBar,
    QLabel, QMessageBox, QFileDialog, QTextEdit
)
from PyQt5.QtCore import Qt, QThread, pyqtSignal
from pathlib import Path
from typing import Optional
from utils.logger import get_logger
from core.downloader import YouTubeDownloader
from core.validator import VideoValidator

logger = get_logger()


class DownloadThread(QThread):
    """
    다운로드 작업을 실행하는 스레드 클래스
    
    별도 스레드에서 다운로드를 실행하여 UI가 블로킹되지 않도록 합니다.
    """
    
    progress_updated = pyqtSignal(float, str)  # progress, status
    download_complete = pyqtSignal(bool, str)   # success, error_msg
    
    def __init__(self, downloader, url: str, output_path: Path, quality: str):
        """
        DownloadThread 초기화
        
        Args:
            downloader: YouTubeDownloader 인스턴스
            url: 다운로드할 URL
            output_path: 저장 경로
            quality: 품질 선택
        """
        super().__init__()
        self.downloader = downloader
        self.url = url
        self.output_path = output_path
        self.quality = quality
    
    def run(self):
        """스레드 실행 메서드"""
        def progress_callback(progress: float, status: str):
            """진행률 콜백 함수"""
            self.progress_updated.emit(progress, status)
        
        try:
            success, error_msg = self.downloader.download(
                self.url,
                self.output_path,
                self.quality,
                progress_callback
            )
            
            if success:
                self.download_complete.emit(True, "")
            else:
                self.download_complete.emit(False, error_msg or "알 수 없는 오류")
                
        except Exception as e:
            error_msg = f"다운로드 중 예외 발생: {str(e)}"
            logger.error(error_msg)
            self.download_complete.emit(False, error_msg)


class MainWindow(QMainWindow):
    """
    YouTube 다운로더 메인 윈도우
    
    사용자 인터페이스를 제공하고 다운로드 작업을 관리합니다.
    """
    
    def __init__(self):
        """UI 초기화"""
        super().__init__()
        self.setWindowTitle("YouTube 동영상 다운로더")
        self.setGeometry(100, 100, 700, 550)
        
        # 다운로더 및 검증기 초기화
        self.downloader = YouTubeDownloader()
        self.validator = VideoValidator()
        
        # 상태 변수
        self.output_path = Path.home() / "Downloads" / "YouTube"
        self.current_url = ""
        self.is_downloading = False
        self.video_metadata = None
        self.download_thread = None
        
        # UI 구성 요소 생성
        self._create_widgets()
        
        logger.info("UI 초기화 완료")
    
    def _create_widgets(self):
        """UI 위젯 생성 및 배치"""
        # 중앙 위젯
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        
        # 메인 레이아웃
        main_layout = QVBoxLayout()
        central_widget.setLayout(main_layout)
        
        # 그리드 레이아웃 (입력 필드들)
        grid_layout = QGridLayout()
        grid_layout.setSpacing(10)
        
        # URL 입력 섹션
        url_label = QLabel("Video URL:")
        grid_layout.addWidget(url_label, 0, 0)
        
        self.url_input = QLineEdit()
        self.url_input.setPlaceholderText("YouTube URL을 입력하세요")
        self.url_input.returnPressed.connect(self._on_validate_url)
        grid_layout.addWidget(self.url_input, 0, 1, 1, 2)
        
        self.validate_btn = QPushButton("URL 검증")
        self.validate_btn.clicked.connect(self._on_validate_url)
        grid_layout.addWidget(self.validate_btn, 0, 3)
        
        # 저장 경로 섹션
        path_label = QLabel("저장 경로:")
        grid_layout.addWidget(path_label, 1, 0)
        
        self.path_input = QLineEdit()
        self.path_input.setText(str(self.output_path))
        self.path_input.setReadOnly(True)
        grid_layout.addWidget(self.path_input, 1, 1, 1, 2)
        
        self.browse_btn = QPushButton("찾아보기")
        self.browse_btn.clicked.connect(self._on_browse_path)
        grid_layout.addWidget(self.browse_btn, 1, 3)
        
        # 품질 선택 섹션
        quality_label = QLabel("품질 선택:")
        grid_layout.addWidget(quality_label, 2, 0)
        
        self.quality_combo = QComboBox()
        self.quality_combo.addItem("최고 품질 (자동)")
        self.quality_combo.setEditable(False)
        grid_layout.addWidget(self.quality_combo, 2, 1, 1, 3)
        
        # 권한 확인 체크박스
        self.permission_checkbox = QCheckBox("I confirm I have legal rights to download")
        self.permission_checkbox.setChecked(False)
        grid_layout.addWidget(self.permission_checkbox, 3, 0, 1, 4)
        
        # 다운로드 버튼
        self.download_btn = QPushButton("Download")
        self.download_btn.setEnabled(False)
        self.download_btn.clicked.connect(self._on_download)
        grid_layout.addWidget(self.download_btn, 4, 0, 1, 4)
        
        # 진행률 표시 섹션
        progress_label = QLabel("진행률:")
        grid_layout.addWidget(progress_label, 5, 0)
        
        self.progress_bar = QProgressBar()
        self.progress_bar.setMinimum(0)
        self.progress_bar.setMaximum(100)
        self.progress_bar.setValue(0)
        grid_layout.addWidget(self.progress_bar, 5, 1, 1, 3)
        
        # 상태 메시지
        self.status_label = QLabel("준비 중...")
        self.status_label.setStyleSheet("color: blue;")
        grid_layout.addWidget(self.status_label, 6, 0, 1, 4)
        
        main_layout.addLayout(grid_layout)
        
        # 구분선
        separator = QLabel()
        separator.setFrameShape(QLabel.HLine)
        separator.setFrameShadow(QLabel.Sunken)
        main_layout.addWidget(separator)
        
        # 정보 텍스트 영역
        info_label = QLabel("정보:")
        main_layout.addWidget(info_label)
        
        self.info_text = QTextEdit()
        self.info_text.setReadOnly(True)
        self.info_text.setMaximumHeight(150)
        main_layout.addWidget(self.info_text)
        
        # 여백 추가
        main_layout.addStretch()
    
    def _log_info(self, message: str):
        """
        정보 텍스트 영역에 메시지 추가
        
        Args:
            message: 표시할 메시지
        """
        self.info_text.append(message)
        # 스크롤을 맨 아래로
        scrollbar = self.info_text.verticalScrollBar()
        scrollbar.setValue(scrollbar.maximum())
    
    def _on_validate_url(self):
        """URL 검증 버튼 클릭 이벤트 처리"""
        url = self.url_input.text().strip()
        if not url:
            QMessageBox.warning(self, "경고", "URL을 입력해주세요.")
            return
        
        self.status_label.setText("URL 검증 중...")
        self._log_info(f"URL 검증 중: {url}")
        
        # URL 형식 검증
        is_valid, error_msg = self.validator.validate(url)
        if not is_valid:
            QMessageBox.critical(self, "오류", f"URL 검증 실패:\n{error_msg}")
            self.status_label.setText("URL 검증 실패")
            self._log_info(f"URL 검증 실패: {error_msg}")
            return
        
        # 메타데이터 조회
        self.status_label.setText("비디오 정보 조회 중...")
        self._log_info("비디오 정보 조회 중...")
        
        try:
            self.video_metadata = self.downloader.get_video_metadata(url)
            if not self.video_metadata:
                QMessageBox.critical(self, "오류", "비디오 정보를 가져올 수 없습니다.")
                self.status_label.setText("정보 조회 실패")
                return
            
            # 비디오 정보 표시
            title = self.video_metadata.get('title', '제목 없음')
            duration = self.video_metadata.get('duration', 0)
            duration_str = f"{duration // 60}:{duration % 60:02d}" if duration else "알 수 없음"
            
            self._log_info(f"제목: {title}")
            self._log_info(f"길이: {duration_str}")
            self._log_info(f"채널: {self.video_metadata.get('uploader', '알 수 없음')}")
            
            # 품질 옵션 업데이트
            qualities = self.downloader.get_available_qualities(url)
            self.quality_combo.clear()
            for q in qualities:
                self.quality_combo.addItem(q['label'])
            
            if qualities:
                self.quality_combo.setCurrentIndex(0)
            
            # 다운로드 버튼 활성화
            self.download_btn.setEnabled(True)
            self.current_url = url
            self.status_label.setText("다운로드 준비 완료")
            self._log_info("다운로드 준비 완료")
            
        except Exception as e:
            error_msg = f"정보 조회 중 오류 발생: {str(e)}"
            QMessageBox.critical(self, "오류", error_msg)
            self.status_label.setText("오류 발생")
            logger.error(error_msg)
            self._log_info(error_msg)
    
    def _on_browse_path(self):
        """저장 경로 선택 버튼 클릭 이벤트 처리"""
        selected_path = QFileDialog.getExistingDirectory(
            self,
            "저장 경로 선택",
            str(self.output_path)
        )
        if selected_path:
            self.output_path = Path(selected_path)
            self.path_input.setText(str(self.output_path))
            self._log_info(f"저장 경로 변경: {self.output_path}")
    
    def _on_download(self):
        """다운로드 버튼 클릭 이벤트 처리"""
        if self.is_downloading:
            QMessageBox.warning(self, "경고", "이미 다운로드가 진행 중입니다.")
            return
        
        if not self.current_url:
            QMessageBox.warning(self, "경고", "먼저 URL을 검증해주세요.")
            return
        
        # 저장 경로 확인
        try:
            path_text = self.path_input.text()
            if path_text:
                self.output_path = Path(path_text)
        except Exception as e:
            QMessageBox.critical(self, "오류", f"저장 경로가 올바르지 않습니다: {str(e)}")
            return
        
        # 권한 확인
        if self.video_metadata:
            user_confirmed = self.permission_checkbox.isChecked()
            has_permission, permission_msg = self.downloader.check_download_permission(
                self.video_metadata,
                user_confirmed
            )
            
            if not has_permission:
                reply = QMessageBox.question(
                    self,
                    "다운로드 권한 확인",
                    f"{permission_msg}\n\n그래도 다운로드를 진행하시겠습니까?",
                    QMessageBox.Yes | QMessageBox.No,
                    QMessageBox.No
                )
                if reply == QMessageBox.No:
                    return
        
        # 품질 선택
        quality_label = self.quality_combo.currentText()
        quality = "best"  # 기본값
        qualities = self.downloader.get_available_qualities(self.current_url)
        for q in qualities:
            if q['label'] == quality_label:
                quality = q['id']
                break
        
        # 다운로드 시작
        self.is_downloading = True
        self.download_btn.setEnabled(False)
        self.progress_bar.setValue(0)
        self.status_label.setText("다운로드 시작...")
        self._log_info(f"다운로드 시작: {self.current_url}")
        self._log_info(f"저장 경로: {self.output_path}")
        self._log_info(f"품질: {quality_label}")
        
        # 다운로드 스레드 생성 및 시작
        self.download_thread = DownloadThread(
            self.downloader,
            self.current_url,
            self.output_path,
            quality
        )
        self.download_thread.progress_updated.connect(self._update_progress)
        self.download_thread.download_complete.connect(self._on_download_complete)
        self.download_thread.start()
    
    def _update_progress(self, progress: float, status: str):
        """
        진행률 업데이트
        
        Args:
            progress: 진행률 (0-100)
            status: 상태 메시지
        """
        self.progress_bar.setValue(int(progress))
        self.status_label.setText(status)
    
    def _on_download_complete(self, success: bool, error_msg: str):
        """
        다운로드 완료 처리
        
        Args:
            success: 성공 여부
            error_msg: 에러 메시지 (실패 시)
        """
        self.is_downloading = False
        self.download_btn.setEnabled(True)
        
        if self.download_thread:
            self.download_thread.quit()
            self.download_thread.wait()
            self.download_thread = None
        
        if success:
            self.progress_bar.setValue(100)
            self.status_label.setText("다운로드 완료!")
            self._log_info("다운로드 완료!")
            QMessageBox.information(self, "완료", "다운로드가 완료되었습니다.")
        else:
            self.progress_bar.setValue(0)
            self.status_label.setText(f"오류: {error_msg}")
            self._log_info(f"다운로드 실패: {error_msg}")
            QMessageBox.critical(self, "오류", f"다운로드 실패:\n{error_msg}")


def create_app():
    """
    애플리케이션 생성 및 실행
    
    Returns:
        QMainWindow: PyQt5 메인 윈도우
    """
    from PyQt5.QtWidgets import QApplication
    import sys
    
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    return app, window
