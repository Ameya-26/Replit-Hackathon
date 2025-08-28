# Overview

Swaas is a Flask-based web application that helps users find cheaper alternatives to prescribed medicines. The app offers two search methods: text-based medicine name search and prescription image upload with OCR capabilities. It integrates with external APIs to extract medicine names from prescription images and search for alternative medications, providing users with cost-effective healthcare options.

# User Preferences

Preferred communication style: Simple, everyday language.

# System Architecture

## Frontend Architecture
- **Template Engine**: Jinja2 templates with Bootstrap 5 dark theme for responsive UI
- **Client-side Logic**: Vanilla JavaScript for form validation, image preview, and user interactions
- **Styling**: Custom CSS with Bootstrap integration for modern, accessible design
- **Tab Interface**: Dual search modes (text input and image upload) with seamless switching

## Backend Architecture
- **Web Framework**: Flask with modular service layer separation
- **Request Handling**: RESTful endpoints for text search and image upload processing
- **File Management**: Secure file upload handling with validation and size limits (16MB)
- **Error Handling**: Comprehensive error handling with user-friendly flash messages

## Data Processing
- **OCR Integration**: Google Gemini Vision API (Gemini-2.5-Pro) for extracting medicine names from prescription images
- **Medicine Search**: Perplexity API integration for finding medicine alternatives
- **Image Processing**: Base64 encoding for API transmission with support for multiple image formats

## Security & Validation
- **File Upload Security**: Secure filename handling and file type validation
- **Input Validation**: Medicine name length validation and sanitization
- **Session Management**: Flask session handling with configurable secret keys
- **CORS Protection**: Built-in Flask security features

## Configuration Management
- **Environment Variables**: API keys and configuration through environment variables
- **Upload Settings**: Configurable file size limits and allowed file extensions
- **Logging**: Structured logging for debugging and monitoring

# External Dependencies

## AI/ML Services
- **Google Gemini API**: Gemini-2.5-Pro model for prescription image analysis and medicine name extraction
- **Perplexity API**: Medicine alternative search and recommendation engine

## Frontend Libraries
- **Bootstrap 5**: UI framework with dark theme support
- **Font Awesome 6.4.0**: Icon library for enhanced user interface
- **CDN Delivery**: External CDN hosting for frontend assets

## Python Libraries
- **Flask**: Core web framework for application structure
- **Werkzeug**: Secure filename handling and utility functions
- **Google GenAI**: Official Google Gemini client library for vision API integration
- **Requests**: HTTP client for external API communication

## Infrastructure
- **File System**: Local file storage for uploaded prescription images
- **Environment Configuration**: Support for development and production environments
- **Logging System**: Python's built-in logging for application monitoring