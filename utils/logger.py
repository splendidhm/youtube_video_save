"""
로깅 유틸리티 모듈

애플리케이션 전역에서 사용할 로깅 기능을 제공합니다.
파일 및 콘솔 출력을 지원합니다.
"""

import logging
import os
from datetime import datetime
from pathlib import Path


class AppLogger:
    """애플리케이션 로거 클래스"""
    
    _instance = None
    _logger = None
    
    def __new__(cls):
        """싱글톤 패턴으로 로거 인스턴스 생성"""
        if cls._instance is None:
            cls._instance = super(AppLogger, cls).__new__(cls)
            cls._instance._initialize_logger()
        return cls._instance
    
    def _initialize_logger(self):
        """로거 초기화"""
        self._logger = logging.getLogger('YouTubeDownloader')
        self._logger.setLevel(logging.DEBUG)
        
        # 기존 핸들러 제거 (중복 방지)
        if self._logger.handlers:
            return
        
        # 로그 포맷 설정
        formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
        
        # 콘솔 핸들러
        console_handler = logging.StreamHandler()
        console_handler.setLevel(logging.INFO)
        console_handler.setFormatter(formatter)
        self._logger.addHandler(console_handler)
        
        # 파일 핸들러 (로그 디렉토리에 저장)
        log_dir = Path(__file__).parent.parent / 'logs'
        log_dir.mkdir(exist_ok=True)
        
        log_file = log_dir / f'downloader_{datetime.now().strftime("%Y%m%d")}.log'
        file_handler = logging.FileHandler(log_file, encoding='utf-8')
        file_handler.setLevel(logging.DEBUG)
        file_handler.setFormatter(formatter)
        self._logger.addHandler(file_handler)
    
    @property
    def logger(self):
        """로거 인스턴스 반환"""
        return self._logger
    
    def debug(self, message: str):
        """디버그 레벨 로그"""
        self._logger.debug(message)
    
    def info(self, message: str):
        """정보 레벨 로그"""
        self._logger.info(message)
    
    def warning(self, message: str):
        """경고 레벨 로그"""
        self._logger.warning(message)
    
    def error(self, message: str):
        """에러 레벨 로그"""
        self._logger.error(message)
    
    def critical(self, message: str):
        """치명적 에러 레벨 로그"""
        self._logger.critical(message)


def get_logger():
    """
    로거 인스턴스를 반환하는 편의 함수
    
    Returns:
        AppLogger: 로거 싱글톤 인스턴스
    """
    return AppLogger().logger




