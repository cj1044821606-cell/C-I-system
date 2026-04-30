import React from 'react'
import ReactDOM from 'react-dom/client'
import { ConfigProvider } from 'antd'

import App from './App'
import './index.css'
import './i18n/config'

ReactDOM.createRoot(document.getElementById('root')!).render(
  <React.StrictMode>
    <ConfigProvider
      theme={{
        token: {
          colorPrimary: '#0b6e4f',
          colorBgLayout: '#f5f3ec',
          colorLink: '#0b6e4f',
          borderRadius: 14,
        },
      }}
    >
      <App />
    </ConfigProvider>
  </React.StrictMode>,
)

