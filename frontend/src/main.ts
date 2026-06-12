import { createApp } from 'vue'
import { createPinia } from 'pinia'
import naive from 'naive-ui'
import App from './App.vue'
import { i18n } from './i18n/index.js'
import './style.css'

createApp(App).use(createPinia()).use(i18n).use(naive).mount('#app')
