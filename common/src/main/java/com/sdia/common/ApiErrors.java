package com.sdia.common;

import java.util.Map;
import java.util.concurrent.CompletionException;
import java.util.concurrent.ExecutionException;
import org.axonframework.commandhandling.CommandExecutionException;
import org.axonframework.modelling.command.AggregateNotFoundException;
import org.springframework.http.HttpStatus;
import org.springframework.http.ProblemDetail;
import org.springframework.security.access.AccessDeniedException;
import org.springframework.web.bind.MethodArgumentNotValidException;
import org.springframework.web.bind.annotation.ExceptionHandler;
import org.springframework.web.bind.annotation.RestControllerAdvice;
import org.springframework.web.server.ResponseStatusException;
import org.springframework.web.client.RestClientResponseException;

@RestControllerAdvice
public class ApiErrors {
    @ExceptionHandler(MethodArgumentNotValidException.class)
    ProblemDetail validation(MethodArgumentNotValidException error) {
        ProblemDetail detail = ProblemDetail.forStatusAndDetail(HttpStatus.BAD_REQUEST, "Check the submitted fields");
        detail.setProperty("errors", error.getBindingResult().getFieldErrors().stream()
                .map(e -> Map.of("field", e.getField(), "message", String.valueOf(e.getDefaultMessage()))).toList());
        return detail;
    }
    @ExceptionHandler({IllegalArgumentException.class, CommandExecutionException.class, AggregateNotFoundException.class,
            CompletionException.class, ExecutionException.class})
    ProblemDetail command(Exception error) {
        Throwable cause = error;
        while (cause.getCause() != null) cause = cause.getCause();
        HttpStatus status = cause instanceof AggregateNotFoundException ? HttpStatus.NOT_FOUND : HttpStatus.CONFLICT;
        if (cause instanceof IllegalArgumentException) status = HttpStatus.BAD_REQUEST;
        return ProblemDetail.forStatusAndDetail(status, String.valueOf(cause.getMessage()));
    }
    @ExceptionHandler(ResponseStatusException.class)
    ProblemDetail status(ResponseStatusException error) {
        return ProblemDetail.forStatusAndDetail(error.getStatusCode(), String.valueOf(error.getReason()));
    }
    @ExceptionHandler(RestClientResponseException.class)
    ProblemDetail downstream(RestClientResponseException error) {
        return ProblemDetail.forStatusAndDetail(error.getStatusCode(), "Referenced customer/product is not accessible");
    }
    @ExceptionHandler(AccessDeniedException.class)
    ProblemDetail forbidden(AccessDeniedException error) {
        return ProblemDetail.forStatusAndDetail(HttpStatus.FORBIDDEN, error.getMessage());
    }
}

