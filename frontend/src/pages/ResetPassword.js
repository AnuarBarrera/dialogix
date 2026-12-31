import React, { useState, useEffect } from 'react';
import { useNavigate, useLocation, Link as RouterLink } from 'react-router-dom';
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
import { CheckCircle, Error, Lock } from '@mui/icons-material';
import api from '../api';

function ResetPassword() {
  const [password, setPassword] = useState('');
  const [confirmPassword, setConfirmPassword] = useState('');
  const [loading, setLoading] = useState(false);
  const [success, setSuccess] = useState(false);
  const [error, setError] = useState('');
  const [passwordError, setPasswordError] = useState('');
  const [token, setToken] = useState('');
  const navigate = useNavigate();
  const location = useLocation();

  useEffect(() => {
    // Get token from URL parameters
    const urlParams = new URLSearchParams(location.search);
    const resetToken = urlParams.get('token');
    
    if (!resetToken) {
      setError('Falta el token de restablecimiento en la URL. Por favor solicita un nuevo restablecimiento de contraseña.');
      return;
    }
    
    setToken(resetToken);
  }, [location]);

  const validatePassword = (password) => {
    const regex = /^(?=.*[a-z])(?=.*[A-Z])(?=.*\d)[A-Za-z\d]{8,}$/;
    return regex.test(password);
  };

  const handleSubmit = async (event) => {
    event.preventDefault();
    setError('');
    setPasswordError('');

    if (!token) {
      setError('Token de restablecimiento inválido. Por favor solicita un nuevo restablecimiento de contraseña.');
      return;
    }

    if (password !== confirmPassword) {
      setError('Las contraseñas no coinciden.');
      return;
    }

    if (!validatePassword(password)) {
      setPasswordError('La contraseña debe tener al menos 8 caracteres, con una letra mayúscula, una minúscula y un número.');
      return;
    }

    setLoading(true);
    try {
      await api.post('/tenants/password-reset-confirm/', {
        token,
        new_password: password,
      });
      
      setSuccess(true);
    } catch (err) {
      const errorMessage = err.response?.data?.error || 'Error al restablecer la contraseña. El enlace puede ser inválido o estar vencido.';
      setError(errorMessage);
      console.error('Password reset error:', err);
    } finally {
      setLoading(false);
    }
  };

  const handleGoToLogin = () => {
    navigate('/login');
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
            Restablecimiento de Contraseña Exitoso
          </Typography>

          <Box sx={{ textAlign: 'center', mt: 4 }}>
            <CheckCircle sx={{ fontSize: 80, color: 'success.main', mb: 2 }} />
            <Alert severity="success" sx={{ mb: 3 }}>
              <Typography variant="h6" gutterBottom>
                ¡Contraseña Actualizada!
              </Typography>
              <Typography variant="body1">
                Tu contraseña ha sido actualizada exitosamente. Ahora puedes iniciar sesión con tu nueva contraseña.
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
        </Box>
      </Container>
    );
  }

  if (error && !token) {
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
            Enlace de Restablecimiento Inválido
          </Typography>

          <Box sx={{ textAlign: 'center', mt: 4 }}>
            <Error sx={{ fontSize: 80, color: 'error.main', mb: 2 }} />
            <Alert severity="error" sx={{ mb: 3 }}>
              <Typography variant="h6" gutterBottom>
                Token de Restablecimiento Faltante
              </Typography>
              <Typography variant="body1">
                {error}
              </Typography>
            </Alert>

            <Box sx={{ display: 'flex', gap: 2, justifyContent: 'center' }}>
              <Button
                component={RouterLink}
                to="/forgot-password"
                variant="contained"
              >
                Solicitar Nuevo Restablecimiento
              </Button>
              <Button
                component={RouterLink}
                to="/login"
                variant="outlined"
              >
                Ir al Inicio de Sesión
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
        <Lock sx={{ fontSize: 40, color: 'primary.main', mb: 2 }} />
        <Typography component="h1" variant="h5" gutterBottom>
          Establecer Nueva Contraseña
        </Typography>

        <Typography variant="body2" color="text.secondary" sx={{ mb: 3, textAlign: 'center' }}>
          Ingresa tu nueva contraseña a continuación.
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
            name="password"
            label="Nueva Contraseña"
            type="password"
            id="password"
            autoComplete="new-password"
            autoFocus
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            error={!!passwordError}
            helperText={passwordError || 'Mínimo 8 caracteres, con mayúscula, minúscula y un número.'}
          />

          <TextField
            margin="normal"
            required
            fullWidth
            name="confirmPassword"
            label="Confirmar Nueva Contraseña"
            type="password"
            id="confirmPassword"
            autoComplete="new-password"
            value={confirmPassword}
            onChange={(e) => setConfirmPassword(e.target.value)}
          />

          <Button
            type="submit"
            fullWidth
            variant="contained"
            sx={{ mt: 3, mb: 2 }}
            disabled={loading || !token}
          >
            {loading ? <CircularProgress size={24} color="inherit" /> : 'Actualizar Contraseña'}
          </Button>

          <Box sx={{ textAlign: 'center' }}>
            <Link component={RouterLink} to="/login" variant="body2">
              Volver al Inicio de Sesión
            </Link>
          </Box>
        </Box>
      </Box>
    </Container>
  );
}

export default ResetPassword;