// Secure logging utility for production
const isDevelopment = process.env.NODE_ENV === 'development';

class Logger {
  static log(...args) {
    if (isDevelopment) {
      console.log(...args);
    }
  }

  static warn(...args) {
    if (isDevelopment) {
      console.warn(...args);
    }
  }

  static error(...args) {
    // Always log errors but sanitize sensitive data
    const sanitizedArgs = args.map(arg => this.sanitize(arg));
    console.error(...sanitizedArgs);
  }

  static info(...args) {
    if (isDevelopment) {
      console.info(...args);
    }
  }

  static debug(...args) {
    if (isDevelopment) {
      console.debug(...args);
    }
  }

  // Sanitize sensitive information
  static sanitize(data) {
    if (typeof data === 'string') {
      // Remove tokens, emails, and other sensitive patterns
      return data
        .replace(/\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b/g, '[EMAIL]')
        .replace(/\b[A-Za-z0-9-_]{20,}\b/g, '[TOKEN]')
        .replace(/tenant_id["']?\s*:\s*["']?[^"',\s}]+/gi, 'tenant_id: "[TENANT_ID]"');
    }

    if (typeof data === 'object' && data !== null) {
      const sanitized = { ...data };

      // Remove sensitive fields
      const sensitiveFields = [
        'token', 'access', 'refresh', 'password', 'tenant_id',
        'email', 'api_key', 'secret', 'auth', 'authorization'
      ];

      sensitiveFields.forEach(field => {
        if (sanitized[field]) {
          sanitized[field] = '[REDACTED]';
        }
      });

      return sanitized;
    }

    return data;
  }
}

export default Logger;