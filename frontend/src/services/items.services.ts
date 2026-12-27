import itemsApi from '@/api/items/items.api'
import axios from 'axios'
import { toast } from 'vue-sonner'

export async function getItemsService(pagina: number, limite: number, busqueda: string) {
  try {
    const req = await itemsApi.obtenerItems({ pagina, limite, busqueda })

    return req.data
  } catch (e: unknown) {
    if (axios.isAxiosError(e)) {
      toast.error(e.response?.data?.detail || 'Error al obtener los archivos y carpetas', {
        id: 'error-items',
      })
    } else {
      toast.error('Error al obtener los archivos y carpetas', { id: 'error-items' })
    }
    throw e
  }
}

export async function getItemsFolderService(
  idCarpeta: string,
  pagina: number,
  limite: number,
  busqueda: string,
) {
  try {
    const req = await itemsApi.obtenerItemsCarpeta(idCarpeta, { pagina, limite, busqueda })

    return req.data
  } catch (e: unknown) {
    if (axios.isAxiosError(e)) {
      toast.error(e.response?.data?.detail || 'Error al obtener los detalles de la carpeta', {
        id: 'error-items-folder',
      })
    } else {
      toast.error('Error al obtener los detalles de la carpeta', { id: 'error-items-folder' })
    }
    throw e
  }
}

export async function getItemsTrashService(pagina: number, limite: number, busqueda: string) {
  try {
    const req = await itemsApi.obtenerItemsPapelera({ pagina, limite, busqueda })

    return req.data
  } catch (e: unknown) {
    if (axios.isAxiosError(e)) {
      toast.error(e.response?.data?.detail || 'Error al obtener los detalles de la papelera', {
        id: 'error-items-trash',
      })
    } else {
      toast.error('Error al obtener los detalles de la papelera', { id: 'error-items-trash' })
    }
    throw e
  }
}

export async function getItemsFolderTrashService(
  idCarpeta: string,
  pagina: number,
  limite: number,
  busqueda: string,
) {
  try {
    const req = await itemsApi.obtenerItemsCarpetaPapelera(idCarpeta, { pagina, limite, busqueda })

    return req.data
  } catch (e: unknown) {
    if (axios.isAxiosError(e)) {
      toast.error(e.response?.data?.detail || 'Error al obtener los detalles de la carpeta', {
        id: 'error-items-folder-trash',
      })
    } else {
      toast.error('Error al obtener los detalles de la carpeta', { id: 'error-items-folder-trash' })
    }
    throw e
  }
}

export async function getReceivedItemsService(pagina: number, limite: number, busqueda: string) {
  try {
    const req = await itemsApi.obtenerItemsRecibidos({ pagina, limite, busqueda })

    return req.data
  } catch (e: unknown) {
    if (axios.isAxiosError(e)) {
      toast.error(
        e.response?.data?.detail || 'Error al obtener los archivos y carpetas recibidos',
        {
          id: 'error-items-received',
        },
      )
    } else {
      toast.error('Error al obtener los archivos y carpetas recibidos', {
        id: 'error-items-received',
      })
    }
    throw e
  }
}

export async function getSentItemsService(pagina: number, limite: number, busqueda: string) {
  try {
    const req = await itemsApi.obtenerItemsCompartidos({ pagina, limite, busqueda })

    return req.data
  } catch (e: unknown) {
    if (axios.isAxiosError(e)) {
      toast.error(
        e.response?.data?.detail || 'Error al obtener los archivos y carpetas compartidos',
        { id: 'error-items-sent' },
      )
    } else {
      toast.error('Error al obtener los archivos y carpetas compartidos', {
        id: 'error-items-sent',
      })
    }
    throw e
  }
}
