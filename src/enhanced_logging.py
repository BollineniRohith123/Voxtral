"""
Enhanced Logging System for Voxtral Real-Time Speech Understanding
Provides comprehensive logging with session tracking, performance metrics, and structured output
"""

import logging
import time
import uuid
from typing import Dict, Any, Optional
from functools import wraps
from contextlib import contextmanager
import json
from datetime import datetime

class SessionLogger:
    """Enhanced logger with session tracking and performance metrics"""
    
    def __init__(self, name: str, session_id: Optional[str] = None):
        self.logger = logging.getLogger(name)
        self.session_id = session_id or str(uuid.uuid4())
        self.start_time = time.time()
        self.metrics = {
            'total_requests': 0,
            'total_errors': 0,
            'total_processing_time': 0,
            'audio_chunks_processed': 0,
            'model_inferences': 0,
            'websocket_connections': 0,
            'websocket_disconnections': 0
        }
        
    def _log_with_context(self, level: int, message: str, extra_data: Dict[str, Any] = None):
        """Log with session context and metrics"""
        context = {
            'session_id': self.session_id,
            'timestamp': datetime.utcnow().isoformat(),
            'session_duration': time.time() - self.start_time,
            'metrics': self.metrics.copy()
        }
        
        if extra_data:
            context.update(extra_data)
        
        # Format message with context
        formatted_message = f"[{self.session_id[:8]}] {message}"
        
        # Add context as extra fields
        self.logger.log(level, formatted_message, extra=context)
        
        # Also log as JSON for structured logging
        json_log = {
            'level': logging.getLevelName(level),
            'message': message,
            'context': context
        }
        
        # Print JSON log for external log aggregators
        print(f"JSON_LOG: {json.dumps(json_log)}")
    
    def debug(self, message: str, **kwargs):
        self._log_with_context(logging.DEBUG, message, kwargs)
    
    def info(self, message: str, **kwargs):
        self._log_with_context(logging.INFO, message, kwargs)
    
    def warning(self, message: str, **kwargs):
        self._log_with_context(logging.WARNING, message, kwargs)
    
    def error(self, message: str, **kwargs):
        self.metrics['total_errors'] += 1
        self._log_with_context(logging.ERROR, message, kwargs)
    
    def critical(self, message: str, **kwargs):
        self.metrics['total_errors'] += 1
        self._log_with_context(logging.CRITICAL, message, kwargs)
    
    # Metric tracking methods
    def increment_requests(self):
        self.metrics['total_requests'] += 1
    
    def increment_audio_chunks(self):
        self.metrics['audio_chunks_processed'] += 1
    
    def increment_model_inferences(self):
        self.metrics['model_inferences'] += 1
    
    def increment_websocket_connections(self):
        self.metrics['websocket_connections'] += 1
    
    def increment_websocket_disconnections(self):
        self.metrics['websocket_disconnections'] += 1
    
    def add_processing_time(self, duration: float):
        self.metrics['total_processing_time'] += duration
    
    def get_metrics(self) -> Dict[str, Any]:
        """Get current metrics with calculated averages"""
        metrics = self.metrics.copy()
        
        if metrics['total_requests'] > 0:
            metrics['avg_processing_time'] = metrics['total_processing_time'] / metrics['total_requests']
            metrics['error_rate'] = metrics['total_errors'] / metrics['total_requests']
        else:
            metrics['avg_processing_time'] = 0
            metrics['error_rate'] = 0
        
        metrics['session_duration'] = time.time() - self.start_time
        metrics['requests_per_second'] = metrics['total_requests'] / max(metrics['session_duration'], 1)
        
        return metrics

def performance_logger(logger: SessionLogger):
    """Decorator to log function performance"""
    def decorator(func):
        @wraps(func)
        async def async_wrapper(*args, **kwargs):
            start_time = time.time()
            function_name = func.__name__
            
            logger.debug(f"Starting {function_name}", 
                        function=function_name, 
                        args_count=len(args), 
                        kwargs_keys=list(kwargs.keys()))
            
            try:
                result = await func(*args, **kwargs)
                duration = time.time() - start_time
                
                logger.info(f"Completed {function_name}", 
                           function=function_name,
                           duration_ms=round(duration * 1000, 2),
                           success=True)
                
                logger.add_processing_time(duration)
                logger.increment_requests()
                
                return result
                
            except Exception as e:
                duration = time.time() - start_time
                
                logger.error(f"Failed {function_name}", 
                            function=function_name,
                            duration_ms=round(duration * 1000, 2),
                            error_type=type(e).__name__,
                            error_message=str(e),
                            success=False)
                
                raise
        
        @wraps(func)
        def sync_wrapper(*args, **kwargs):
            start_time = time.time()
            function_name = func.__name__
            
            logger.debug(f"Starting {function_name}", 
                        function=function_name, 
                        args_count=len(args), 
                        kwargs_keys=list(kwargs.keys()))
            
            try:
                result = func(*args, **kwargs)
                duration = time.time() - start_time
                
                logger.info(f"Completed {function_name}", 
                           function=function_name,
                           duration_ms=round(duration * 1000, 2),
                           success=True)
                
                logger.add_processing_time(duration)
                logger.increment_requests()
                
                return result
                
            except Exception as e:
                duration = time.time() - start_time
                
                logger.error(f"Failed {function_name}", 
                            function=function_name,
                            duration_ms=round(duration * 1000, 2),
                            error_type=type(e).__name__,
                            error_message=str(e),
                            success=False)
                
                raise
        
        # Return appropriate wrapper based on function type
        if hasattr(func, '__code__') and func.__code__.co_flags & 0x80:  # CO_COROUTINE
            return async_wrapper
        else:
            return sync_wrapper
    
    return decorator

@contextmanager
def log_operation(logger: SessionLogger, operation_name: str, **context):
    """Context manager for logging operations with timing"""
    start_time = time.time()
    
    logger.info(f"Starting operation: {operation_name}", 
               operation=operation_name, 
               **context)
    
    try:
        yield
        duration = time.time() - start_time
        
        logger.info(f"Completed operation: {operation_name}", 
                   operation=operation_name,
                   duration_ms=round(duration * 1000, 2),
                   success=True,
                   **context)
        
    except Exception as e:
        duration = time.time() - start_time
        
        logger.error(f"Failed operation: {operation_name}", 
                    operation=operation_name,
                    duration_ms=round(duration * 1000, 2),
                    error_type=type(e).__name__,
                    error_message=str(e),
                    success=False,
                    **context)
        
        raise

class WebSocketLogger(SessionLogger):
    """Specialized logger for WebSocket connections"""
    
    def __init__(self, connection_id: str):
        super().__init__("websocket", connection_id)
        self.connection_start = time.time()
        self.messages_sent = 0
        self.messages_received = 0
        self.bytes_sent = 0
        self.bytes_received = 0
    
    def log_connection_start(self, client_info: Dict[str, Any]):
        self.increment_websocket_connections()
        self.info("WebSocket connection established", 
                 client_info=client_info,
                 connection_time=datetime.utcnow().isoformat())
    
    def log_connection_end(self, close_code: int, reason: str):
        self.increment_websocket_disconnections()
        duration = time.time() - self.connection_start
        
        self.info("WebSocket connection closed", 
                 close_code=close_code,
                 reason=reason,
                 connection_duration=round(duration, 2),
                 messages_sent=self.messages_sent,
                 messages_received=self.messages_received,
                 bytes_sent=self.bytes_sent,
                 bytes_received=self.bytes_received)
    
    def log_message_sent(self, message_type: str, size: int):
        self.messages_sent += 1
        self.bytes_sent += size
        self.debug("WebSocket message sent", 
                  message_type=message_type,
                  size_bytes=size,
                  total_sent=self.messages_sent)
    
    def log_message_received(self, message_type: str, size: int):
        self.messages_received += 1
        self.bytes_received += size
        self.debug("WebSocket message received", 
                  message_type=message_type,
                  size_bytes=size,
                  total_received=self.messages_received)
    
    def log_audio_processing(self, processing_time: float, speech_detected: bool, audio_quality: float):
        self.increment_audio_chunks()
        self.info("Audio chunk processed", 
                 processing_time_ms=round(processing_time * 1000, 2),
                 speech_detected=speech_detected,
                 audio_quality=round(audio_quality, 3),
                 total_chunks=self.metrics['audio_chunks_processed'])

class ModelLogger(SessionLogger):
    """Specialized logger for model operations"""
    
    def __init__(self, model_name: str):
        super().__init__("model", f"model_{model_name}")
        self.model_name = model_name
        self.inference_times = []
        self.token_counts = []
    
    def log_model_load(self, load_time: float, model_size: str, device: str):
        self.info("Model loaded successfully", 
                 model_name=self.model_name,
                 load_time_seconds=round(load_time, 2),
                 model_size=model_size,
                 device=device)
    
    def log_inference(self, inference_time: float, input_tokens: int, output_tokens: int, response_text: str):
        self.increment_model_inferences()
        self.inference_times.append(inference_time)
        self.token_counts.append(output_tokens)
        
        # Calculate tokens per second
        tokens_per_second = output_tokens / inference_time if inference_time > 0 else 0
        
        self.info("Model inference completed", 
                 inference_time_ms=round(inference_time * 1000, 2),
                 input_tokens=input_tokens,
                 output_tokens=output_tokens,
                 tokens_per_second=round(tokens_per_second, 2),
                 response_length=len(response_text),
                 total_inferences=self.metrics['model_inferences'])
    
    def get_inference_stats(self) -> Dict[str, float]:
        """Get inference performance statistics"""
        if not self.inference_times:
            return {}
        
        return {
            'avg_inference_time': sum(self.inference_times) / len(self.inference_times),
            'min_inference_time': min(self.inference_times),
            'max_inference_time': max(self.inference_times),
            'avg_tokens_per_inference': sum(self.token_counts) / len(self.token_counts) if self.token_counts else 0,
            'total_inferences': len(self.inference_times)
        }

# Global logger registry
_logger_registry: Dict[str, SessionLogger] = {}

def get_session_logger(name: str, session_id: Optional[str] = None) -> SessionLogger:
    """Get or create a session logger"""
    key = f"{name}_{session_id}" if session_id else name
    
    if key not in _logger_registry:
        _logger_registry[key] = SessionLogger(name, session_id)
    
    return _logger_registry[key]

def get_websocket_logger(connection_id: str) -> WebSocketLogger:
    """Get or create a WebSocket logger"""
    key = f"websocket_{connection_id}"
    
    if key not in _logger_registry:
        _logger_registry[key] = WebSocketLogger(connection_id)
    
    return _logger_registry[key]

def get_model_logger(model_name: str) -> ModelLogger:
    """Get or create a model logger"""
    key = f"model_{model_name}"
    
    if key not in _logger_registry:
        _logger_registry[key] = ModelLogger(model_name)
    
    return _logger_registry[key]

def cleanup_logger(logger_id: str):
    """Remove logger from registry"""
    if logger_id in _logger_registry:
        del _logger_registry[logger_id]

def get_all_metrics() -> Dict[str, Any]:
    """Get metrics from all active loggers"""
    all_metrics = {}
    
    for logger_id, logger in _logger_registry.items():
        all_metrics[logger_id] = logger.get_metrics()
    
    return all_metrics
