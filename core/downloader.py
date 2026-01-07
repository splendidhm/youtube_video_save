"""
비디오 다운로더 모듈

추상 인터페이스를 통한 다운로더 구현을 제공합니다.
법적 제약사항을 준수하며 플랫폼 보안 메커니즘을 우회하지 않습니다.
"""

from abc import ABC, abstractmethod
from typing import Optional, Callable, Dict, List, Tuple
from pathlib import Path
import yt_dlp
from utils.logger import get_logger
from core.progress import ProgressTracker, create_ytdlp_progress_hook

logger = get_logger()


class VideoDownloader(ABC):
    """
    비디오 다운로더 추상 기본 클래스
    
    다양한 플랫폼의 다운로더를 구현하기 위한 인터페이스를 정의합니다.
    """
    
    @abstractmethod
    def validate_source(self, url: str) -> bool:
        """
        소스 URL 검증
        
        Args:
            url: 비디오 URL
            
        Returns:
            bool: 유효한 URL인지 여부
        """
        pass
    
    @abstractmethod
    def check_download_permission(
        self, 
        metadata: Dict, 
        user_confirmed: bool = False
    ) -> Tuple[bool, str]:
        """
        다운로드 권한 확인
        
        Args:
            metadata: 비디오 메타데이터
            user_confirmed: 사용자 확인 여부
            
        Returns:
            Tuple[bool, str]: (허용 여부, 메시지)
        """
        pass
    
    @abstractmethod
    def get_available_qualities(self, url: str) -> List[Dict]:
        """
        사용 가능한 품질 옵션 조회
        
        Args:
            url: 비디오 URL
            
        Returns:
            List[Dict]: 품질 옵션 리스트 [{'id': 'best', 'label': '최고 품질'}, ...]
        """
        pass
    
    @abstractmethod
    def download(
        self,
        url: str,
        output_path: Path,
        quality: str = 'best',
        progress_callback: Optional[Callable[[float, str], None]] = None
    ) -> Tuple[bool, Optional[str]]:
        """
        비디오 다운로드
        
        Args:
            url: 비디오 URL
            output_path: 저장 경로
            quality: 품질 선택 ('best', 'worst', 또는 특정 포맷 ID)
            progress_callback: 진행률 콜백 함수 (progress: float, status: str) -> None
            
        Returns:
            Tuple[bool, Optional[str]]: (성공 여부, 에러 메시지)
        """
        pass


class YouTubeDownloader(VideoDownloader):
    """
    YouTube 비디오 다운로더 구현
    
    yt-dlp 라이브러리를 사용하여 YouTube 비디오를 다운로드합니다.
    법적 제약사항을 준수하며 DRM 보호 콘텐츠는 다운로드할 수 없습니다.
    """
    
    def __init__(self):
        """YouTubeDownloader 초기화"""
        self.supported_formats = ['best', 'worst', 'mp4', 'webm']
        logger.debug("YouTubeDownloader 초기화됨")
    
    def validate_source(self, url: str) -> bool:
        """
        YouTube URL 검증
        
        Args:
            url: YouTube URL
            
        Returns:
            bool: 유효한 YouTube URL인지 여부
        """
        from core.validator import URLValidator
        validator = URLValidator()
        is_valid, _ = validator.validate_url(url)
        return is_valid
    
    def check_download_permission(
        self, 
        metadata: Dict, 
        user_confirmed: bool = False
    ) -> Tuple[bool, str]:
        """
        다운로드 권한 확인
        
        Args:
            metadata: 비디오 메타데이터
            user_confirmed: 사용자 확인 여부
            
        Returns:
            Tuple[bool, str]: (허용 여부, 메시지)
        """
        from core.validator import PermissionChecker
        checker = PermissionChecker()
        return checker.check_download_permission(metadata, user_confirmed)
    
    def get_video_metadata(self, url: str) -> Optional[Dict]:
        """
        비디오 메타데이터 조회
        
        Args:
            url: YouTube URL
            
        Returns:
            Optional[Dict]: 메타데이터 딕셔너리 또는 None
        """
        try:
            ydl_opts = {
                'quiet': True,
                'no_warnings': True,
            }
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                info = ydl.extract_info(url, download=False)
                return info
        except Exception as e:
            logger.error(f"메타데이터 조회 실패: {e}")
            return None
    
    def get_available_qualities(self, url: str) -> List[Dict]:
        """
        사용 가능한 품질 옵션 조회
        
        Args:
            url: YouTube URL
            
        Returns:
            List[Dict]: 품질 옵션 리스트
        """
        try:
            metadata = self.get_video_metadata(url)
            if not metadata:
                return [{'id': 'best', 'label': '최고 품질 (자동)'}]
            
            formats = metadata.get('formats', [])
            quality_options = [
                {'id': 'best', 'label': '최고 품질 (자동)'},
                {'id': 'worst', 'label': '최저 품질 (자동)'},
            ]
            
            # 고유한 해상도 추출
            resolutions = set()
            for fmt in formats:
                height = fmt.get('height')
                if height:
                    resolutions.add(height)
            
            # 해상도별 옵션 추가
            for res in sorted(resolutions, reverse=True):
                quality_options.append({
                    'id': f'{res}p',
                    'label': f'{res}p'
                })
            
            logger.info(f"사용 가능한 품질 옵션: {len(quality_options)}개")
            return quality_options
            
        except Exception as e:
            logger.error(f"품질 옵션 조회 실패: {e}")
            return [{'id': 'best', 'label': '최고 품질 (자동)'}]
    
    def download(
        self,
        url: str,
        output_path: Path,
        quality: str = 'best',
        progress_callback: Optional[Callable[[float, str], None]] = None
    ) -> Tuple[bool, Optional[str]]:
        """
        YouTube 비디오 다운로드
        
        Args:
            url: YouTube URL
            output_path: 저장 경로 (디렉토리)
            quality: 품질 선택
            progress_callback: 진행률 콜백 함수
            
        Returns:
            Tuple[bool, Optional[str]]: (성공 여부, 에러 메시지)
        """
        try:
            # 출력 경로 확인 및 생성
            output_path = Path(output_path)
            if not output_path.exists():
                output_path.mkdir(parents=True, exist_ok=True)
                logger.info(f"저장 디렉토리 생성: {output_path}")
            
            if not output_path.is_dir():
                return False, "출력 경로가 디렉토리가 아닙니다."
            
            # 진행률 추적기 초기화
            tracker = ProgressTracker(progress_callback)
            progress_hook = create_ytdlp_progress_hook(tracker)
            
            # 품질 옵션 설정
            format_selector = self._get_format_selector(quality)
            
            # yt-dlp 옵션 설정
            ydl_opts = {
                'format': format_selector,
                'outtmpl': str(output_path / '%(title)s.%(ext)s'),
                'progress_hooks': [progress_hook],
                'noplaylist': True,  # 플레이리스트는 다운로드하지 않음
                'extract_flat': False,
            }
            
            logger.info(f"다운로드 시작: {url} -> {output_path} (품질: {quality})")
            tracker.update(0, "다운로드 준비 중...")
            
            # 다운로드 실행
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                ydl.download([url])
            
            tracker.update(100, "다운로드 완료!")
            logger.info("다운로드 성공")
            return True, None
            
        except yt_dlp.utils.DownloadError as e:
            error_msg = f"다운로드 실패: {str(e)}"
            logger.error(error_msg)
            if progress_callback:
                progress_callback(0, error_msg)
            return False, error_msg
        
        except Exception as e:
            error_msg = f"예상치 못한 오류: {str(e)}"
            logger.error(error_msg)
            if progress_callback:
                progress_callback(0, error_msg)
            return False, error_msg
    
    def _get_format_selector(self, quality: str) -> str:
        """
        품질 문자열을 yt-dlp 포맷 선택자로 변환
        
        Args:
            quality: 품질 선택 ('best', 'worst', '1080p' 등)
            
        Returns:
            str: yt-dlp 포맷 선택자
        """
        if quality == 'best':
            return 'bestvideo+bestaudio/best'
        elif quality == 'worst':
            return 'worstvideo+worstaudio/worst'
        elif quality.endswith('p'):
            # 해상도 기반 선택 (예: '1080p')
            height = quality.replace('p', '')
            try:
                height_int = int(height)
                return f'bestvideo[height<={height_int}]+bestaudio/best[height<={height_int}]'
            except ValueError:
                return 'bestvideo+bestaudio/best'
        else:
            return 'bestvideo+bestaudio/best'

