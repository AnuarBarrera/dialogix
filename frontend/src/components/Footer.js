import React from 'react';
import { Box, Typography, Link } from '@mui/material';

const Footer = () => {
  return (
    <Box
      component="footer"
      sx={{
        py: 2,
        px: 2,
        mt: 'auto',
        textAlign: 'center',
        borderTop: '1px solid',
        borderColor: 'divider',
        backgroundColor: 'background.paper',
      }}
    >
      <Typography variant="body2" color="text.secondary">
        Desarrollado por{' '}
        <Link
          href="https://anuarbarrera.dev"
          target="_blank"
          rel="noopener noreferrer"
          color="primary"
          sx={{
            textDecoration: 'none',
            fontWeight: 'medium',
            '&:hover': {
              textDecoration: 'underline',
            },
          }}
        >
          Anuar Barrera
        </Link>
      </Typography>
    </Box>
  );
};

export default Footer;