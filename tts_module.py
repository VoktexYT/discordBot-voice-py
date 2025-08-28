"""
Text-to-Speech Module for Discord Bot
A modular, async-compatible TTS generator using Google Text-to-Speech (gTTS)
"""

import asyncio
import logging
from io import BytesIO
from typing import Dict, Optional, Union
from functools import lru_cache

try:
    from gtts import gTTS, lang
except ImportError:
    raise ImportError("gTTS is required. Install it with: pip install gtts")


class TTSError(Exception):
    """Base exception for TTS-related errors"""
    pass


class InvalidLanguageError(TTSError):
    """Raised when an invalid language code is provided"""
    pass


class TextProcessingError(TTSError):
    """Raised when text cannot be processed"""
    pass


class NetworkError(TTSError):
    """Raised when network-related errors occur"""
    pass


class TextToSpeech:
    """
    Asynchronous Text-to-Speech generator using Google TTS
    
    Example usage:
        tts = TextToSpeech()
        audio_buffer = await tts.generate_audio("Hello world!", "en")
        languages = tts.get_supported_languages()
    """
    
    def __init__(self, logger: Optional[logging.Logger] = None):
        """
        Initialize the TTS generator
        
        Args:
            logger: Optional logger instance for debugging
        """
        self.logger = logger or logging.getLogger(__name__)
        self._languages_cache: Optional[Dict[str, str]] = None
        
    @lru_cache(maxsize=1)
    def get_supported_languages(self) -> Dict[str, str]:
        """
        Get dictionary of supported language codes and their names
        
        Returns:
            Dict mapping language codes to language names
            Example: {'en': 'English', 'es': 'Spanish', ...}
        """
        try:
            return lang.tts_langs()
        except Exception as e:
            self.logger.error(f"Failed to fetch supported languages: {e}")
            # Return a minimal set of commonly used languages as fallback
            return {
                'en': 'English',
                'es': 'Spanish',
                'fr': 'French',
                'de': 'German',
                'it': 'Italian',
                'pt': 'Portuguese',
                'ru': 'Russian',
                'ja': 'Japanese',
                'ko': 'Korean',
                'zh': 'Chinese'
            }
    
    def validate_text(self, text: Union[str, None]) -> str:
        """
        Validate and clean input text
        
        Args:
            text: Input text to validate
            
        Returns:
            Cleaned text string
            
        Raises:
            TextProcessingError: If text is invalid
        """
        if text is None:
            raise TextProcessingError("Text cannot be None")
        
        if not isinstance(text, str):
            try:
                text = str(text)
            except Exception as e:
                raise TextProcessingError(f"Cannot convert input to string: {e}")
        
        # Strip whitespace
        text = text.strip()
        
        if not text:
            raise TextProcessingError("Text cannot be empty")
        
        # Check text length (gTTS has a limit)
        if len(text) > 5000:
            self.logger.warning("Text exceeds 5000 characters, truncating...")
            text = text[:5000]
        
        return text
    
    def validate_language(self, language: str) -> str:
        """
        Validate language code
        
        Args:
            language: Language code to validate
            
        Returns:
            Valid language code
            
        Raises:
            InvalidLanguageError: If language code is invalid
        """
        if not language:
            raise InvalidLanguageError("Language code cannot be empty")
        
        supported_languages = self.get_supported_languages()
        
        # Handle case variations
        language = language.lower().strip()
        
        if language not in supported_languages:
            # Try to find partial matches
            for code in supported_languages:
                if language in code or code.startswith(language):
                    self.logger.info(f"Using language code '{code}' for input '{language}'")
                    return code
            
            raise InvalidLanguageError(
                f"Language '{language}' is not supported. "
                f"Available languages: {', '.join(sorted(supported_languages.keys()))}"
            )
        
        return language
    
    def _generate_audio_sync(self, text: str, language: str = 'en', slow: bool = False) -> BytesIO:
        """
        Synchronous method to generate audio (internal use)
        
        Args:
            text: Text to convert to speech
            language: Language code
            slow: Whether to use slow speech
            
        Returns:
            BytesIO buffer containing audio data
            
        Raises:
            Various TTSError subclasses on failure
        """
        # Validate inputs
        text = self.validate_text(text)
        language = self.validate_language(language)
        
        try:
            # Create gTTS object
            tts = gTTS(text=text, lang=language, slow=slow)
            
            # Generate audio to BytesIO buffer
            audio_buffer = BytesIO()
            tts.write_to_fp(audio_buffer)
            
            # Reset buffer position for reading
            audio_buffer.seek(0)
            
            # Set a name attribute for Discord file upload
            audio_buffer.name = "tts_audio.mp3"
            
            return audio_buffer
            
        except AssertionError as e:
            # gTTS raises AssertionError for some validation errors
            raise TextProcessingError(f"Text validation error: {e}")
        except ValueError as e:
            # gTTS raises ValueError for language-related errors
            raise InvalidLanguageError(f"Language error: {e}")
        except ConnectionError as e:
            raise NetworkError(f"Network connection error: {e}")
        except TimeoutError as e:
            raise NetworkError(f"Request timeout: {e}")
        except Exception as e:
            # Check if it's a network-related error
            error_msg = str(e).lower()
            if any(word in error_msg for word in ['connection', 'network', 'timeout', 'http']):
                raise NetworkError(f"Network error during TTS generation: {e}")
            else:
                raise TTSError(f"Unexpected error during TTS generation: {e}")
    
    async def generate_audio(
        self,
        text: str,
        language: str = 'en',
        slow: bool = False
    ) -> BytesIO:
        """
        Asynchronously generate audio from text
        
        Args:
            text: Text to convert to speech
            language: Language code (default: 'en')
            slow: Whether to use slow speech (default: False)
            
        Returns:
            BytesIO buffer containing MP3 audio data
            
        Raises:
            TextProcessingError: If text is None or empty
            InvalidLanguageError: If language code is invalid
            NetworkError: If network-related errors occur
            TTSError: For other TTS-related errors
            
        Example:
            tts = TextToSpeech()
            audio = await tts.generate_audio("Hello world!", "en")
        """
        loop = asyncio.get_event_loop()
        
        try:
            # Run the synchronous method in a thread pool
            audio_buffer = await loop.run_in_executor(
                None,
                self._generate_audio_sync,
                text,
                language,
                slow
            )
            
            self.logger.info(
                f"Successfully generated audio: "
                f"text_length={len(text)}, language={language}, slow={slow}"
            )
            
            return audio_buffer
            
        except Exception as e:
            self.logger.error(f"Failed to generate audio: {e}")
            raise
    
    async def generate_audio_safe(
        self,
        text: str,
        language: str = 'en',
        slow: bool = False,
        fallback_text: str = "Text-to-speech generation failed"
    ) -> tuple[Optional[BytesIO], Optional[str]]:
        """
        Safe version of generate_audio that returns None on error
        
        Args:
            text: Text to convert to speech
            language: Language code
            slow: Whether to use slow speech
            fallback_text: Text to use if original fails
            
        Returns:
            Tuple of (audio_buffer or None, error_message or None)
        """
        try:
            audio = await self.generate_audio(text, language, slow)
            return audio, None
        except Exception as e:
            error_msg = str(e)
            self.logger.error(f"TTS generation failed, attempting fallback: {error_msg}")
            
            # Try with fallback text in English
            if text != fallback_text:
                try:
                    audio = await self.generate_audio(fallback_text, 'en', False)
                    return audio, f"Original TTS failed: {error_msg}"
                except Exception as fallback_error:
                    self.logger.error(f"Fallback TTS also failed: {fallback_error}")
            
            return None, error_msg
    
    def is_language_supported(self, language: str) -> bool:
        """
        Check if a language code is supported
        
        Args:
            language: Language code to check
            
        Returns:
            True if supported, False otherwise
        """
        try:
            self.validate_language(language)
            return True
        except InvalidLanguageError:
            return False
    
    def get_language_name(self, language_code: str) -> Optional[str]:
        """
        Get the full name of a language from its code
        
        Args:
            language_code: Language code (e.g., 'en')
            
        Returns:
            Language name (e.g., 'English') or None if not found
        """
        languages = self.get_supported_languages()
        return languages.get(language_code.lower())


# Convenience function for quick TTS generation
async def quick_tts(text: str, language: str = 'en') -> BytesIO:
    """
    Quick helper function to generate TTS without instantiating a class
    
    Args:
        text: Text to convert
        language: Language code
        
    Returns:
        BytesIO audio buffer
    """
    tts = TextToSpeech()
    return await tts.generate_audio(text, language)


# Example usage and testing
if __name__ == "__main__":
    import sys
    
    # Set up logging
    logging.basicConfig(level=logging.INFO)
    
    async def test_tts():
        """Test the TTS module"""
        tts = TextToSpeech()
        
        # Test 1: Basic generation
        print("Test 1: Basic TTS generation...")
        try:
            audio = await tts.generate_audio("Hello world! This is a test.", "en")
            print(f"✓ Generated audio buffer: {len(audio.getvalue())} bytes")
        except Exception as e:
            print(f"✗ Failed: {e}")
        
        # Test 2: Get supported languages
        print("\nTest 2: Getting supported languages...")
        languages = tts.get_supported_languages()
        print(f"✓ Found {len(languages)} supported languages")
        print(f"  Sample: {list(languages.items())[:5]}")
        
        # Test 3: Error handling - empty text
        print("\nTest 3: Testing error handling...")
        try:
            await tts.generate_audio("")
            print("✗ Should have raised an error for empty text")
        except TextProcessingError as e:
            print(f"✓ Correctly caught empty text error: {e}")
        
        # Test 4: Safe generation with fallback
        print("\nTest 4: Safe generation with fallback...")
        audio, error = await tts.generate_audio_safe("", "invalid_lang")
        if error:
            print(f"✓ Handled error gracefully: {error}")
        
        # Test 5: Different languages
        print("\nTest 5: Testing different languages...")
        for lang_code, lang_name in [('es', 'Spanish'), ('fr', 'French'), ('ja', 'Japanese')]:
            try:
                audio = await tts.generate_audio(f"Hello in {lang_name}", lang_code)
                print(f"✓ Generated {lang_name} audio: {len(audio.getvalue())} bytes")
            except Exception as e:
                print(f"✗ Failed for {lang_name}: {e}")
    
    # Run tests
    if len(sys.argv) > 1 and sys.argv[1] == "test":
        asyncio.run(test_tts())
    else:
        print("Run with 'test' argument to run tests: python tts_module.py test")