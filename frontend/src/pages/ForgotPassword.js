import React, { useState } from 'react';
import { Link as RouterLink } from 'react-router-dom';
import {
  Container,
  Box,
  Typography,
  TextField,
  Button,
  Link,
  Alert,
  CircularProgress,
} from '@mui/material';
import { ArrowBack, Email } from '@mui/icons-material';
import api from '../api';

function ForgotPassword() {
  const [email, setEmail] = useState('');
  const [loading, setLoading] = useState(false);
  const [success, setSuccess] = useState(false);
  const [error, setError] = useState('');

  const handleSubmit = async (event) => {
    event.preventDefault();
    setError('');
    setLoading(true);

    if (!email) {
      setError('Se requiere una dirección de correo electrónico.');
      setLoading(false);
      return;
    }

    try {
      await api.post('/tenants/password-reset-request/', { email });
      setSuccess(true);
    } catch (err) {
      const errorMessage = err.response?.data?.error || 'Error al enviar el correo de restablecimiento. Por favor intenta de nuevo.';
      setError(errorMessage);
      console.error('Password reset request error:', err);
    } finally {
      setLoading(false);
    }
  };

  if (success) {
    return (
      <Container component="main" maxWidth="sm">
        <Box
          sx={{
            marginTop: 8,
            display: 'flex',
            flexDirection: 'column',
            alignItems: 'center',
          }}
        >
          <Typography component="h1" variant="h4" gutterBottom>
            Revisa tu Correo
          </Typography>

          <Box sx={{ textAlign: 'center', mt: 4 }}>
            <Email sx={{ fontSize: 80, color: 'primary.main', mb: 2 }} />
            <Alert severity="success" sx={{ mb: 3 }}>
              <Typography variant="h6" gutterBottom>
                ¡Enlace de Restablecimiento Enviado!
              </Typography>
              <Typography variant="body1" gutterBottom>
                Hemos enviado un enlace de restablecimiento de contraseña a <strong>{email}</strong>
              </Typography>
              <Typography variant="body2" color="text.secondary">
                Por favor revisa tu correo y haz clic en el enlace para restablecer tu contraseña.
              </Typography>
            </Alert>

            <Typography variant="body2" color="text.secondary" sx={{ mb: 3 }}>
              ¿No recibiste el correo? Revisa tu carpeta de spam o intenta de nuevo.
            </Typography>

            <Box sx={{ display: 'flex', gap: 2, justifyContent: 'center' }}>
              <Button
                variant="outlined"
                startIcon={<ArrowBack />}
                onClick={() => setSuccess(false)}
              >
                Probar Otro Correo
              </Button>
              <Button
                component={RouterLink}
                to="/login"
                variant="contained"
              >
                Volver al Inicio de Sesión
              </Button>
            </Box>
          </Box>
        </Box>
      </Container>
    );
  }

  return (
    <Container component="main" maxWidth="xs">
      <Box
        sx={{
          marginTop: 8,
          display: 'flex',
          flexDirection: 'column',
          alignItems: 'center',
        }}
      >
        <Typography component="h1" variant="h5" gutterBottom>
          Restablecer tu Contraseña
        </Typography>

        <Typography variant="body2" color="text.secondary" sx={{ mb: 3, textAlign: 'center' }}>
          Ingresa tu dirección de correo electrónico y te enviaremos un enlace para restablecer tu contraseña.
        </Typography>

        <Box component="form" onSubmit={handleSubmit} noValidate sx={{ mt: 1 }}>
          {error && (
            <Alert severity="error" sx={{ width: '100%', mb: 2 }}>
              {error}
            </Alert>
          )}

          <TextField
            margin="normal"
            required
            fullWidth
            id="email"
            label="Correo Electrónico"
            name="email"
            autoComplete="email"
            autoFocus
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            error={!!error}
          />

          <Button
            type="submit"
            fullWidth
            variant="contained"
            sx={{ mt: 3, mb: 2 }}
            disabled={loading}
          >
            {loading ? <CircularProgress size={24} color="inherit" /> : 'Enviar Enlace de Restablecimiento'}
          </Button>

          <Box sx={{ textAlign: 'center' }}>
            <Link component={RouterLink} to="/login" variant="body2">
              <ArrowBack sx={{ fontSize: 16, mr: 1, verticalAlign: 'middle' }} />
              Volver al Inicio de Sesión
            </Link>
          </Box>
        </Box>
      </Box>
    </Container>
  );
}

export default ForgotPassword;