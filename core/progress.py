"""
진행률 콜백 처리 모듈

다운로드 진행률을 추적하고 UI에 업데이트하는 기능을 제공합니다.
"""

from typing import Callable, Optional
from utils.logger import get_logger

logger = get_logger()


class ProgressTracker:
    """
    다운로드 진행률 추적 클래스
    
    콜백 함수를 통해 UI에 진행률을 업데이트합니다.
    """
    
    def __init__(self, progress_callback: Optional[Callable[[float, str], None]] = None):
        """
        ProgressTracker 초기화
        
        Args:
            progress_callback: 진행률 업데이트 콜백 함수
                             (progress: float, status: str) -> None
        """
        self.progress_callback = progress_callback
        self.current_progress = 0.0
        self.status_message = "준비 중..."
        logger.debug("ProgressTracker 초기화됨")
    
    def update(self, progress: float, status: str = ""):
        """
        진행률 업데이트
        
        Args:
            progress: 진행률 (0.0 ~ 100.0)
            status: 상태 메시지
        """
        # 진행률 범위 검증
        progress = max(0.0, min(100.0, progress))
        
        self.current_progress = progress
        if status:
            self.status_message = status
        
        logger.debug(f"진행률 업데이트: {progress:.1f}% - {status}")
        
        # 콜백 함수 호출
        if self.progress_callback:
            try:
                self.progress_callback(progress, status)
            except Exception as e:
                logger.error(f"진행률 콜백 실행 중 오류: {e}")
    
    def reset(self):
        """진행률 초기화"""
        self.current_progress = 0.0
        self.status_message = "준비 중..."
        if self.progress_callback:
            try:
                self.progress_callback(0.0, "준비 중...")
            except Exception as e:
                logger.error(f"진행률 리셋 중 오류: {e}")


def create_ytdlp_progress_hook(tracker: ProgressTracker) -> Callable:
    """
    yt-dlp용 진행률 훅 함수 생성
    
    Args:
        tracker: ProgressTracker 인스턴스
        
    Returns:
        yt-dlp 호환 진행률 콜백 함수
    """
    def progress_hook(d: dict):
        """
        yt-dlp 진행률 딕셔너리를 처리하는 훅 함수
        
        Args:
            d: yt-dlp 진행률 정보 딕셔너리
        """
        if d['status'] == 'downloading':
            # 다운로드 중
            if 'total_bytes' in d:
                # 전체 크기를 알 수 있는 경우
                downloaded = d.get('downloaded_bytes', 0)
                total = d.get('total_bytes', 1)
                progress = (downloaded / total) * 100
                speed = d.get('speed', 0)
                speed_str = f"{speed / 1024 / 1024:.2f} MB/s" if speed else "계산 중..."
                tracker.update(progress, f"다운로드 중... {speed_str}")
            elif '_percent_str' in d:
                # 퍼센트 문자열이 있는 경우
                percent_str = d['_percent_str'].strip().replace('%', '')
                try:
                    progress = float(percent_str)
                    tracker.update(progress, "다운로드 중...")
                except ValueError:
                    tracker.update(0, "다운로드 중...")
            else:
                tracker.update(0, "다운로드 중...")
        
        elif d['status'] == 'finished':
            # 다운로드 완료
            tracker.update(100.0, "다운로드 완료!")
            logger.info("다운로드 완료")
        
        elif d['status'] == 'error':
            # 에러 발생
            error_msg = d.get('error', '알 수 없는 오류')
            tracker.update(0, f"오류: {error_msg}")
            logger.error(f"다운로드 오류: {error_msg}")
    
    return progress_hook




