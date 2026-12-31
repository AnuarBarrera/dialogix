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
import api from '../api';
import { logRegistration } from '../utils/analytics'; // Import analytics

function Register() {
  const [tenantName, setTenantName] = useState('');
  const [username, setUsername] = useState(''); // New state for username
  const [usernameError, setUsernameError] = useState(''); // New state for username validation
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [confirmPassword, setConfirmPassword] = useState('');
  const [passwordError, setPasswordError] = useState('');
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);
  const [registrationComplete, setRegistrationComplete] = useState(false);
  const [userEmail, setUserEmail] = useState('');

  const validatePassword = (password) => {
    const regex = /^(?=.*[a-z])(?=.*[A-Z])(?=.*\d)[A-Za-z\d]{8,}$/;
    return regex.test(password);
  };

  const validateUsername = (username) => {
    // Django username validator: only letters, numbers, and @/./+/-/_ characters
    const regex = /^[a-zA-Z0-9@.+\-_]+$/;
    return regex.test(username);
  };

  const handleSubmit = async (event) => {
    event.preventDefault();
    setError('');
    setPasswordError('');
    setUsernameError('');

    if (!validateUsername(username)) {
      setUsernameError('El nombre de usuario solo puede contener letras, números y los caracteres @/./+/-/_');
      return;
    }

    if (password !== confirmPassword) {
      setError('Las contraseñas no coinciden.');
      return;
    }

    if (!validatePassword(password)) {
      setPasswordError('La contraseña debe tener al menos 8 caracteres, incluyendo una letra mayúscula, una minúscula y un número.');
      return;
    }

    setLoading(true);
    try {
      await api.post('/tenants/register/', {
        name: tenantName,
        username,
        email,
        password,
      });

      // Track successful registration
      logRegistration();

      // Show email verification message
      setUserEmail(email);
      setRegistrationComplete(true);

    } catch (err) {
      const errorMessage = err.response?.data?.error || err.response?.data?.detail || err.response?.data?.email?.[0] || 'El registro falló. Es posible que el correo electrónico ya esté en uso o los datos sean inválidos.';
      setError(errorMessage);
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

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
        <Typography component="h1" variant="h5" sx={{ fontWeight: 'bold' }}>
          Crear Cuenta
        </Typography>

        <Alert severity="info" sx={{ mt: 2, mb: 2 }}>
          <Typography variant="body2">
            <strong>Nota:</strong> Actualmente, la plataforma solo admite cuentas de Gmail y utiliza Gemini como modelo de IA.
          </Typography>
        </Alert>

        {registrationComplete ? (
          <Box sx={{ mt: 3, textAlign: 'center' }}>
            <Alert severity="success" sx={{ mb: 3 }}>
              <Typography variant="h6" gutterBottom>
                ¡Revisa tu correo electrónico!
              </Typography>
              <Typography variant="body1" gutterBottom>
                Hemos enviado un enlace de verificación a <strong>{userEmail}</strong>
              </Typography>
              <Typography variant="body2" color="text.secondary">
                Por favor, haz clic en el enlace de tu correo para completar tu registro y acceder a tu cuenta.
              </Typography>
            </Alert>
            <Typography variant="body2" color="text.secondary" sx={{ mb: 2 }}>
              ¿No recibiste el correo? Revisa tu carpeta de spam o intenta registrarte nuevamente.
            </Typography>
            <Link component={RouterLink} to="/login" variant="body2">
              Volver al inicio de sesión
            </Link>
          </Box>
        ) : (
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
              id="tenantName"
              label="Nombre de la Empresa"
              name="tenantName"
              autoComplete="organization"
              autoFocus
              value={tenantName}
              onChange={(e) => setTenantName(e.target.value)}
              helperText="Ingresa el nombre de tu empresa u organización"
            />
            <TextField
              margin="normal"
              required
              fullWidth
              id="username"
              label="Nombre de Usuario"
              name="username"
              autoComplete="username"
              value={username}
              onChange={(e) => {
                // Automatically replace spaces with underscores
                const sanitizedValue = e.target.value.replace(/\s+/g, '_');
                setUsername(sanitizedValue);
              }}
              error={!!usernameError}
              helperText={usernameError || 'Solo letras, números y los caracteres @/./+/-/_ están permitidos (e.g. Test_user)'}
            />
            <TextField
              margin="normal"
              required
              fullWidth
              id="email"
              label="Correo Electrónico"
              name="email"
              autoComplete="email"
              type="email"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              helperText="Ingresa un correo electrónico válido (preferiblemente Gmail)"
            />
            <TextField
              margin="normal"
              required
              fullWidth
              name="password"
              label="Contraseña"
              type="password"
              id="password"
              autoComplete="new-password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              error={!!passwordError}
              helperText={passwordError || 'Mínimo 8 caracteres: debe incluir una mayúscula, una minúscula y un número'}
            />
            <TextField
              margin="normal"
              required
              fullWidth
              name="confirmPassword"
              label="Confirmar Contraseña"
              type="password"
              id="confirmPassword"
              autoComplete="new-password"
              value={confirmPassword}
              onChange={(e) => setConfirmPassword(e.target.value)}
              helperText="Ingresa la misma contraseña para confirmar"
            />
            <Button
              type="submit"
              fullWidth
              variant="contained"
              sx={{ mt: 3, mb: 2 }}
              disabled={loading}
            >
              {loading ? <CircularProgress size={24} color="inherit" /> : 'Crear Cuenta'}
            </Button>
            <Link component={RouterLink} to="/login" variant="body2">
              ¿Ya tienes una cuenta? Inicia sesión
            </Link>
          </Box>
        )}
      </Box>
    </Container>
  );
}

export default Register;
