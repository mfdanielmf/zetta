import { createRouter, createWebHistory } from 'vue-router'
import { useAuthStore } from '@/stores/auth.store'
import { toast } from 'vue-sonner'
import queryClient from '@/queries/queryClient'
import itemsApi from '@/api/items/items.api'
import config from '@/config/config'
import { useFolderStore } from '@/stores/folder.store'
import { useUploadStore } from '@/stores/upload.store'
import { useDownloadStore } from '@/stores/download.store'
import { useSelectedStore } from '@/stores/selected.store'

const MainLayout = () => import('@/layouts/MainLayout.vue')
const AuthLayout = () => import('@/layouts/AuthLayout.vue')
const LegalLayout = () => import('@/layouts/LegalLayout.vue')

const RegisterView = () => import('@/views/auth/RegisterView.vue')
const LoginView = () => import('@/views/auth/LoginView.vue')
const FilesView = () => import('@/views/storage/StorageView.vue')
const FolderFilesView = () => import('@/views/storage/FolderFilesView.vue')
const PapeleraView = () => import('@/views/trash/PapeleraView.vue')
const FolderFilesPapeleraView = () => import('@/views/trash/FolderFilesPapeleraView.vue')
const ReceivedView = () => import('@/views/shared/ReceivedView.vue')
const SentView = () => import('@/views/shared/SentView.vue')
const SharedFolderView = () => import('@/views/shared/SharedFolderView.vue')
const NotFoundView = () => import('@/views/NotFoundView.vue')
const FavoriteView = () => import('@/views/favorite/FavoriteView.vue')

const router = createRouter({
  history: createWebHistory(import.meta.env.BASE_URL),
  scrollBehavior(to, from, savedPosition) {
    if (to.meta.legalTitle || from.meta.legalTitle) {
      return savedPosition ?? { top: 0 }
    }
  },
  routes: [
    {
      path: '/',
      component: MainLayout,
      meta: { authRequired: true },
      redirect: { name: 'archivos' },
      children: [
        {
          path: 'storage',
          children: [
            {
              path: '',
              name: 'archivos',
              component: FilesView,
            },
            {
              path: ':id',
              name: 'carpeta',
              component: FolderFilesView,
            },
          ],
        },
        {
          path: 'trash',
          children: [
            {
              path: '',
              name: 'papelera',
              component: PapeleraView,
            },
            {
              path: ':id',
              name: 'carpetaPapelera',
              component: FolderFilesPapeleraView,
            },
          ],
        },
        {
          path: 'shared',
          redirect: { name: 'recibidos' },
          children: [
            {
              path: 'received',
              children: [
                {
                  path: '',
                  name: 'recibidos',
                  component: ReceivedView,
                },
                {
                  path: ':id',
                  name: 'carpetaRecibida',
                  component: SharedFolderView,
                },
              ],
            },
            {
              path: 'sent',
              children: [
                {
                  path: '',
                  name: 'compartidos',
                  component: SentView,
                },
                {
                  path: ':id',
                  name: 'carpetaCompartida',
                  component: SharedFolderView,
                },
              ],
            },
          ],
        },
        {
          path: 'favorite',
          children: [
            {
              path: '',
              name: 'favoritos',
              component: FavoriteView,
            },
            {
              path: ':id',
              name: 'carpetaFavorita',
              component: FolderFilesView,
            },
          ],
        },
      ],
    },
    {
      path: '/auth',
      redirect: { name: 'login' },
      component: AuthLayout,
      children: [
        {
          path: 'register',
          name: 'register',
          component: RegisterView,
        },
        {
          path: 'login',
          name: 'login',
          component: LoginView,
        },
      ],
    },
    {
      path: '/legal',
      component: LegalLayout,
      redirect: { name: 'avisoLegal' },
      children: [
        {
          path: 'aviso-legal',
          name: 'avisoLegal',
          component: () => import('@/views/legal/LegalNoticeView.vue'),
          meta: { legalTitle: 'Aviso legal' },
        },
        {
          path: 'privacidad',
          name: 'privacidad',
          component: () => import('@/views/legal/PrivacyPolicyView.vue'),
          meta: { legalTitle: 'Política de privacidad' },
        },
        {
          path: 'cookies',
          name: 'cookies',
          component: () => import('@/views/legal/CookiePolicyView.vue'),
          meta: { legalTitle: 'Política de cookies' },
        },
      ],
    },
    {
      path: '/:pathMatch(.*)*',
      name: '404',
      component: NotFoundView,
    },
  ],
})

router.beforeEach(async (to) => {
  const authStore = useAuthStore()
  const uploadStore = useUploadStore()
  const downloadStore = useDownloadStore()
  const selectedStore = useSelectedStore()

  selectedStore.reset()

  if (to.meta.authRequired) {
    if (authStore.logueado) return

    const logueado = await authStore.obtenerUsuario()

    if (!logueado) {
      toast.info('Inicia sesión para acceder aquí')

      uploadStore.reset()
      downloadStore.reset()

      return { name: 'login' }
    }
  }

  if (to.name === 'carpeta') {
    const idCarpeta = to.params.id as string

    try {
      await queryClient.query({
        queryKey: ['itemsCarpeta', authStore.usuario?.id, idCarpeta, 1, ''],
        queryFn: async () => {
          const req = await itemsApi.obtenerItemsCarpeta(idCarpeta, {
            pagina: 1,
            limite: config.LIMITE_FETCH,
            busqueda: '',
          })

          return req.data
        },
        retry: false,
      })
    } catch {
      return { name: 'archivos', replace: true }
    }
  }

  if (to.name === 'login' || to.name === 'register') {
    uploadStore.reset()
    downloadStore.reset()
  }
})

// Resetear breadcrumb al salir de los detalles de la carpeta
router.afterEach((to, _from, failure) => {
  if (failure) return

  document.title = to.meta.legalTitle ? `${to.meta.legalTitle} | Zetta` : 'Zetta'

  const folderStore = useFolderStore()

  if (
    to.name != 'carpeta' &&
    to.name != 'carpetaPapelera' &&
    to.name != 'carpetaCompartida' &&
    to.name != 'carpetaRecibida' &&
    to.name != 'carpetaFavorita'
  ) {
    folderStore.limpiarCarpetas()
  }
})

export default router
