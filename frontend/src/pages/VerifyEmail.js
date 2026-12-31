import React, { useState, useEffect, useRef } from 'react';
import { useNavigate, useLocation } from 'react-router-dom';
import {
  Container,
  Box,
  Typography,
  Alert,
  CircularProgress,
  Button,
} from '@mui/material';
import { CheckCircle, Error } from '@mui/icons-material';
import api from '../api';
import { useAuth } from '../AuthContext';

function VerifyEmail() {
  const [status, setStatus] = useState('verifying'); // verifying, success, error
  const [message, setMessage] = useState('');
  const navigate = useNavigate();
  const location = useLocation();
  const { login } = useAuth();
  const hasVerified = useRef(false); // Evita múltiples verificaciones

  useEffect(() => {
    const verifyEmail = async () => {
      // Evita múltiples verificaciones
      if (hasVerified.current) {
        return;
      }
      hasVerified.current = true;

      // Get token from URL parameters
      const urlParams = new URLSearchParams(location.search);
      const token = urlParams.get('token');

      if (!token) {
        setStatus('error');
        setMessage('Falta el token de verificación en la URL.');
        return;
      }

      try {
        const response = await api.post('/tenants/verify-email/', { token });

        // If verification successful, login the user automatically
        const { access, refresh } = response.data;

        if (!access || !refresh) {
          throw new Error('Faltan tokens en la respuesta');
        }

        // Use the login function from AuthContext
        login({ access, refresh });

        setStatus('success');
        setMessage('¡Tu correo ha sido verificado exitosamente! Ahora puedes acceder a tu panel de control.');

      } catch (err) {
        console.error('Email verification error:', err);
        setStatus('error');
        const errorMessage = err.response?.data?.error || 'La verificación del correo falló. El enlace puede ser inválido o estar vencido.';
        setMessage(errorMessage);
      }
    };

    verifyEmail();
  }, [location, login]);

  const handleReturnToRegister = () => {
    navigate('/register');
  };

  const handleGoToLogin = () => {
    navigate('/login');
  };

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
          Verificación de Correo
        </Typography>

        {status === 'verifying' && (
          <Box sx={{ textAlign: 'center', mt: 4 }}>
            <CircularProgress size={60} />
            <Typography variant="h6" sx={{ mt: 2 }}>
              Verificando tu correo...
            </Typography>
            <Typography variant="body2" color="text.secondary">
              Por favor espera mientras confirmamos tu dirección de correo.
            </Typography>
          </Box>
        )}

        {status === 'success' && (
          <Box sx={{ textAlign: 'center', mt: 4 }}>
            <CheckCircle sx={{ fontSize: 80, color: 'success.main', mb: 2 }} />
            <Alert severity="success" sx={{ mb: 3 }}>
              <Typography variant="h6" gutterBottom>
                ¡Correo Verificado Exitosamente!
              </Typography>
              <Typography variant="body1">
                {message}
              </Typography>
            </Alert>
            <Button
              variant="contained"
              size="large"
              onClick={handleGoToLogin}
              sx={{ mt: 2 }}
            >
              Ir al Inicio de Sesión
            </Button>
          </Box>
        )}

        {status === 'error' && (
          <Box sx={{ textAlign: 'center', mt: 4 }}>
            <Error sx={{ fontSize: 80, color: 'error.main', mb: 2 }} />
            <Alert severity="error" sx={{ mb: 3 }}>
              <Typography variant="h6" gutterBottom>
                Verificación Fallida
              </Typography>
              <Typography variant="body1">
                {message}
              </Typography>
            </Alert>
            <Box sx={{ mt: 2, display: 'flex', gap: 2, justifyContent: 'center' }}>
              <Button variant="contained" onClick={handleReturnToRegister}>
                Intentar Registrarse de Nuevo
              </Button>
              <Button variant="outlined" onClick={handleGoToLogin}>
                Ir al Inicio de Sesión
              </Button>
            </Box>
          </Box>
        )}
      </Box>
    </Container>
  );
}

export default VerifyEmail;