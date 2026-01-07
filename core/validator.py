"""
URL 검증 및 다운로드 권한 확인 모듈

URL 형식 검증 및 콘텐츠 다운로드 권한을 확인하는 기능을 제공합니다.
법적 제약사항을 준수하기 위한 검증 로직을 포함합니다.
"""

import re
from typing import Optional, Dict, Tuple
from urllib.parse import urlparse, parse_qs
from utils.logger import get_logger

logger = get_logger()


class URLValidator:
    """URL 검증 클래스"""
    
    # 지원하는 플랫폼 URL 패턴
    YOUTUBE_PATTERNS = [
        r'(?:https?://)?(?:www\.)?(?:youtube\.com/watch\?v=|youtu\.be/)([a-zA-Z0-9_-]{11})',
        r'(?:https?://)?(?:www\.)?youtube\.com/embed/([a-zA-Z0-9_-]{11})',
    ]
    
    def __init__(self):
        """URLValidator 초기화"""
        self.compiled_patterns = [re.compile(pattern) for pattern in self.YOUTUBE_PATTERNS]
        logger.debug("URLValidator 초기화됨")
    
    def validate_url(self, url: str) -> Tuple[bool, Optional[str]]:
        """
        URL 형식 검증
        
        Args:
            url: 검증할 URL 문자열
            
        Returns:
            Tuple[bool, Optional[str]]: (유효성 여부, 에러 메시지)
        """
        if not url or not isinstance(url, str):
            return False, "URL이 비어있습니다."
        
        url = url.strip()
        if not url:
            return False, "URL이 비어있습니다."
        
        # 기본 URL 형식 검증
        try:
            parsed = urlparse(url)
            if not parsed.scheme:
                # 스킴이 없으면 https:// 추가하여 재검증
                url = f"https://{url}"
                parsed = urlparse(url)
            
            if parsed.scheme not in ['http', 'https']:
                return False, "지원하지 않는 URL 프로토콜입니다. (http/https만 지원)"
        except Exception as e:
            logger.error(f"URL 파싱 오류: {e}")
            return False, f"URL 형식이 올바르지 않습니다: {str(e)}"
        
        # YouTube URL 패턴 검증
        for pattern in self.compiled_patterns:
            match = pattern.search(url)
            if match:
                video_id = match.group(1)
                logger.info(f"유효한 YouTube URL 감지: {video_id}")
                return True, None
        
        return False, "지원하지 않는 플랫폼이거나 올바르지 않은 URL 형식입니다."
    
    def extract_video_id(self, url: str) -> Optional[str]:
        """
        URL에서 비디오 ID 추출
        
        Args:
            url: YouTube URL
            
        Returns:
            Optional[str]: 비디오 ID 또는 None
        """
        for pattern in self.compiled_patterns:
            match = pattern.search(url)
            if match:
                return match.group(1)
        return None


class PermissionChecker:
    """
    다운로드 권한 확인 클래스
    
    법적으로 허용된 다운로드인지 확인합니다.
    """
    
    def __init__(self):
        """PermissionChecker 초기화"""
        logger.debug("PermissionChecker 초기화됨")
    
    def check_download_permission(
        self, 
        metadata: Dict, 
        user_confirmed: bool = False
    ) -> Tuple[bool, str]:
        """
        다운로드 권한 확인
        
        Args:
            metadata: 비디오 메타데이터 딕셔너리
            user_confirmed: 사용자가 본인 소유 콘텐츠임을 확인했는지 여부
            
        Returns:
            Tuple[bool, str]: (허용 여부, 메시지)
        """
        # Creative Commons 라이선스 확인
        license_info = metadata.get('license', '').lower()
        if 'creative commons' in license_info or 'cc' in license_info:
            logger.info("Creative Commons 라이선스 확인됨")
            return True, "Creative Commons 라이선스로 다운로드가 허용됩니다."
        
        # 사용자 확인이 있는 경우
        if user_confirmed:
            logger.info("사용자 확인을 통한 다운로드 권한 확인됨")
            return True, "사용자 확인을 통해 다운로드가 허용됩니다."
        
        # 기본적으로는 권한 없음
        warning_msg = (
            "이 콘텐츠는 Creative Commons 라이선스가 아니며, "
            "다운로드 권한이 확인되지 않았습니다.\n\n"
            "다운로드를 진행하려면:\n"
            "1. 본인이 소유한 콘텐츠인지 확인하거나\n"
            "2. 저작권자의 명시적 허가를 받았는지 확인해야 합니다.\n\n"
            "YouTube 서비스 약관 및 저작권법을 준수해야 합니다."
        )
        logger.warning("다운로드 권한 확인 실패")
        return False, warning_msg
    
    def get_license_info(self, metadata: Dict) -> str:
        """
        라이선스 정보 추출
        
        Args:
            metadata: 비디오 메타데이터
            
        Returns:
            str: 라이선스 정보 문자열
        """
        license_info = metadata.get('license', '정보 없음')
        return f"라이선스: {license_info}"


class VideoValidator:
    """
    비디오 검증 통합 클래스
    
    URL 검증과 권한 확인을 통합하여 제공합니다.
    """
    
    def __init__(self):
        """VideoValidator 초기화"""
        self.url_validator = URLValidator()
        self.permission_checker = PermissionChecker()
        logger.debug("VideoValidator 초기화됨")
    
    def validate(self, url: str) -> Tuple[bool, Optional[str]]:
        """
        URL 검증 (간단한 버전)
        
        Args:
            url: 검증할 URL
            
        Returns:
            Tuple[bool, Optional[str]]: (유효성 여부, 에러 메시지)
        """
        return self.url_validator.validate_url(url)
    
    def check_permission(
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
        return self.permission_checker.check_download_permission(metadata, user_confirmed)




