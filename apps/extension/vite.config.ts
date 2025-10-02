import { defineConfig } from 'vite'
import { copyFileSync } from 'fs'
import { resolve } from 'path'

export default defineConfig({
  build: {
    outDir: 'dist',
    rollupOptions: {
      input: {
        content: 'src/content.ts',
        background: 'src/background.ts',
        overlay: 'src/overlay.ts'
      },
      output: {
        entryFileNames: (chunk) => {
          return chunk.name + '.js'
        }
      }
    }
  },
  plugins: [
    {
      name: 'copy-manifest',
      writeBundle() {
        copyFileSync(
          resolve(__dirname, 'manifest.json'),
          resolve(__dirname, 'dist/manifest.json')
        )
      }
    }
  ]
})
