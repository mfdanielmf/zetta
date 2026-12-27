import {
  crearCarpetaAnidadaService,
  crearCarpetasService,
  deleteFolderPermanentService,
  restoreFolderService,
  sendFolderTrashService,
  subirArchivoCarpetaService,
} from '@/services/folder.services'
import { useAuthStore } from '@/stores/auth.store'
import { useMutation, useQueryClient } from '@tanstack/vue-query'
import axios from 'axios'
import { toast } from 'vue-sonner'

export function useCreateFolder() {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: (nombre: string) => crearCarpetasService(nombre),
    onSuccess: (data) => {
      queryClient.invalidateQueries({ queryKey: ['items'] })

      toast.success(data?.msg || 'Se ha creado la carpeta correctamente')
    },
    onError: (e: unknown) => {
      if (axios.isAxiosError(e)) {
        toast.error(e.response?.data?.detail || 'Error al crear la carpeta')
      } else {
        toast.error('Error al crear la carpeta')
      }
    },
  })
}

export function useUploadFileFolder() {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: ({ idCarpeta, data }: { idCarpeta: string; data: FormData }) =>
      subirArchivoCarpetaService(idCarpeta, data),
    onSuccess: (data) => {
      queryClient.invalidateQueries({
        queryKey: ['itemsCarpeta'],
      })

      toast.success(data?.msg || 'Se han subido los archivos correctamente')
    },
    onError: (e: unknown) => {
      if (axios.isAxiosError(e)) {
        toast.error(e.response?.data?.detail || 'Error al subir los archivos')
      } else {
        toast.error('Error al subir los archivos')
      }
    },
  })
}

export function useCreateFolderAnidada() {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: ({
      idCarpetaPadre,
      nombreCarpeta,
    }: {
      idCarpetaPadre: string
      nombreCarpeta: string
    }) => crearCarpetaAnidadaService(idCarpetaPadre, nombreCarpeta),
    onSuccess: (data) => {
      queryClient.invalidateQueries({
        queryKey: ['itemsCarpeta'],
      })

      toast.success(data?.msg || 'Carpeta creada correctamente')
    },
    onError: (e: unknown) => {
      if (axios.isAxiosError(e)) {
        toast.error(e.response?.data?.detail || 'Error al crear la carpeta')
      } else {
        toast.error('Error al crear la carpeta')
      }
    },
  })
}

export function useMoveFolderTrash() {
  const queryClient = useQueryClient()
  const authStore = useAuthStore()

  return useMutation({
    mutationFn: (idCarpeta: string) => sendFolderTrashService(idCarpeta),
    onSuccess: (data) => {
      queryClient.invalidateQueries({
        queryKey: ['items'],
      })

      queryClient.invalidateQueries({
        queryKey: ['itemsPapelera', authStore.usuario?.id],
      })

      queryClient.invalidateQueries({
        queryKey: ['itemsCarpeta'],
      })

      queryClient.invalidateQueries({
        queryKey: ['itemsCarpetaPapelera'],
      })

      queryClient.invalidateQueries({
        queryKey: ['favoritos'],
      })

      toast.success(data?.msg || 'Carpeta eliminada correctamente. Puedes verla en la papelera')
    },
    onError: (e: unknown) => {
      if (axios.isAxiosError(e)) {
        toast.error(e.response?.data?.detail || 'Error al eliminar la carpeta')
      } else {
        toast.error('Error al eliminar la carpeta')
      }
    },
  })
}

export function useRestoreFolder() {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: (idCarpeta: string) => restoreFolderService(idCarpeta),
    onSuccess: (data) => {
      queryClient.invalidateQueries({
        queryKey: ['items'],
      })

      queryClient.invalidateQueries({
        queryKey: ['itemsPapelera'],
      })

      queryClient.invalidateQueries({
        queryKey: ['itemsCarpeta'],
      })

      queryClient.invalidateQueries({
        queryKey: ['favoritos'],
      })

      toast.success(data?.msg || 'Carpeta restaurada correctamente')
    },
    onError: (e: unknown) => {
      if (axios.isAxiosError(e)) {
        toast.error(e.response?.data?.detail || 'Error al restaurar la carpeta')
      } else {
        toast.error('Error al restaurar la carpeta')
      }
    },
  })
}

export function useDeleteFolderPermanent() {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: (idCarpeta: string) => deleteFolderPermanentService(idCarpeta),
    onSuccess: (data) => {
      queryClient.invalidateQueries({
        queryKey: ['itemsPapelera'],
      })

      queryClient.invalidateQueries({
        queryKey: ['itemsCompartidos'],
      })

      queryClient.invalidateQueries({
        queryKey: ['itemsCarpetaPapelera'],
      })

      toast.success(data?.msg || 'Carpeta eliminada correctamente')
    },
    onError: (e: unknown) => {
      if (axios.isAxiosError(e)) {
        toast.error(e.response?.data?.detail || 'Error al eliminar la carpeta')
      } else {
        toast.error('Error al eliminar la carpeta')
      }
    },
  })
}
