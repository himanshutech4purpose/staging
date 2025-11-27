import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

export default defineConfig({
  plugins: [react()],
  server: {
    // CRITICAL: Use 'true' (not '0.0.0.0') to disable host checking
    // 'true' = listen on all interfaces AND disable host validation
    host: true,
    // CRITICAL: Allow ALL hosts - this disables host checking completely
    allowedHosts: true,
    port: 5173,
    strictPort: false,
    // Allow ALL CORS - no restrictions
    cors: {
      origin: '*',
      methods: ['GET', 'POST', 'PUT', 'DELETE', 'OPTIONS', 'PATCH'],
      allowedHeaders: ['*'],
      credentials: false,
    },
    // Disable file system restrictions
    fs: {
      strict: false,
      allow: ['..', '.'],
    },
    // Configure HMR to allow all hosts
    hmr: {
      host: '0.0.0.0',
      clientPort: 5173,
    },
  },
  preview: {
    host: true,
    port: 5173,
    cors: {
      origin: '*',
    },
  },
  // Custom middleware to ensure CORS headers are always set
  configureServer(server) {
    server.middlewares.use((req, res, next) => {
      // Set CORS headers for all requests
      res.setHeader('Access-Control-Allow-Origin', '*')
      res.setHeader('Access-Control-Allow-Methods', 'GET, POST, PUT, DELETE, OPTIONS, PATCH')
      res.setHeader('Access-Control-Allow-Headers', '*')
      if (req.method === 'OPTIONS') {
        res.end()
        return
      }
      next()
    })
  },
})
