<script setup lang="ts">
import type { FavoriteFile, FavoriteFolder } from '@/api/types/types'
import ItemAcciones from '@/components/items/ItemAcciones.vue'
import ItemNombre from '@/components/items/ItemNombre.vue'
import ItemsBuscador from '@/components/items/ItemsBuscador.vue'
import ItemsPaginacion from '@/components/items/ItemsPaginacion.vue'
import ItemsTabla from '@/components/items/ItemsTabla.vue'
import DescargarSeleccionButton from '@/components/multiple/DescargarSeleccionButton.vue'
import Button from '@/components/ui/button/Button.vue'
import Checkbox from '@/components/ui/checkbox/Checkbox.vue'
import { DropdownMenuItem } from '@/components/ui/dropdown-menu'
import Spinner from '@/components/ui/spinner/Spinner.vue'
import { TableCell, TableRow } from '@/components/ui/table'
import { useListadoItems } from '@/composables/useListadoItems'
import { useSeleccionItems } from '@/composables/useSeleccionItems'
import { useGetFavoriteItems, useToggleFavoriteMultiple } from '@/queries/useFavoritesQuery'
import { useMoveFileTrash } from '@/queries/useFilesQuery'
import { useMoveFolderTrash } from '@/queries/useFoldersQuery'
import { useMoveSelectedTrash, useShareMultiple } from '@/queries/useMultipleQuery'
import { useShareFile } from '@/queries/useSharedFilesQuery'
import { useShareFolder } from '@/queries/useSharedFoldersQuery'
import {
  downloadFileService,
  formatDateService,
  formatearTamañoService,
} from '@/services/file.services'
import { downloadFolderService } from '@/services/folder.services'
import { useFolderStore } from '@/stores/folder.store'
import { useSelectedStore } from '@/stores/selected.store'
import esPropietario from '@/utils/esPropietario'
import { elementoItem } from '@/utils/items'
import { Download, Share2, Star, Trash2 } from 'lucide-vue-next'
import { computed, defineAsyncComponent, ref } from 'vue'
import { useRouter } from 'vue-router'
import { toast } from 'vue-sonner'

type ItemFavorito = FavoriteFile | FavoriteFolder

const CompartirCarpetaDialog = defineAsyncComponent(
  () => import('@/components/folders/CompartirCarpetaDialog.vue'),
)
const CompartirArchivoDialog = defineAsyncComponent(
  () => import('@/components/files/CompartirArchivoDialog.vue'),
)
const CompartirMultipleDialog = defineAsyncComponent(
  () => import('@/components/multiple/CompartirMultipleDialog.vue'),
)

const router = useRouter()
const folderStore = useFolderStore()
const selectedStore = useSelectedStore()

const { pagina, limite, busqueda, busquedaDebounced } = useListadoItems()
const { data: dataItems, isLoading: loadingItems } = useGetFavoriteItems(
  pagina,
  limite,
  busquedaDebounced,
)
const { todosSeleccionados, seleccionarTodos, estaSeleccionado, toggleSeleccion } =
  useSeleccionItems(() => dataItems.value?.items)

const { mutateAsync: mutateArchivoPapelera } = useMoveFileTrash()
const { mutateAsync: mutateCarpetaPapelera } = useMoveFolderTrash()
const {
  mutateAsync: mutateCompartirCarpeta,
  isSuccess: successCompartirCarpeta,
  isPending: pendingCompartirCarpeta,
} = useShareFolder()
const {
  mutateAsync: mutateCompartirArchivo,
  isSuccess: successCompartirArchivo,
  isPending: pendingCompartirArchivo,
} = useShareFile()
const {
  mutateAsync: mutatePapeleraSelected,
  isSuccess: successPapeleraSelected,
  isPending: pendingPapeleraSelected,
} = useMoveSelectedTrash()
const {
  mutateAsync: mutateShareMultiple,
  isSuccess: successShareMultiple,
  isPending: pendingShareMultiple,
} = useShareMultiple()
const { toggleFavorite } = useToggleFavoriteMultiple()

// Los favoritos se filtran de forma optimista, por eso se mira la página y no el total
const noData = computed(() => !dataItems.value?.items.length)

const compartirCarpetaAbierto = ref<boolean>(false)
const idCarpetaSeleccionada = ref<string | null>(null)
const compartirArchivoAbierto = ref<boolean>(false)
const idArchivoSeleccionado = ref<string | null>(null)
const compartirMultipleAbierto = ref<boolean>(false)

async function mandarItemPapelera(item: ItemFavorito) {
  try {
    if (item.tipo === 'file') {
      await mutateArchivoPapelera(item.archivo.id)
    } else {
      await mutateCarpetaPapelera(item.carpeta.id)
    }
  } catch {}
}

function handleNavigationDetallesCarpeta(item: ItemFavorito) {
  if (item.tipo === 'file') return

  folderStore.setCarpetaActiva(item.carpeta.id, item.carpeta.nombre_original)

  router.push({ name: 'carpetaFavorita', params: { id: item.carpeta.id } })
}

async function compartirCarpeta(correo: string) {
  try {
    if (idCarpetaSeleccionada.value) {
      await mutateCompartirCarpeta({
        id_carpeta: idCarpetaSeleccionada.value,
        correo_usuario: correo,
      })

      if (successCompartirCarpeta.value) compartirCarpetaAbierto.value = false
    } else {
      toast.error('Error al seleccionar la carpeta a compartir')
    }
  } catch {}
}

async function compartirArchivo(correo: string) {
  try {
    if (idArchivoSeleccionado.value) {
      await mutateCompartirArchivo({
        id_archivo: idArchivoSeleccionado.value,
        correo_usuario: correo,
      })

      if (successCompartirArchivo.value) compartirArchivoAbierto.value = false
    } else {
      toast.error('Error al seleccionar el archivo a compartir')
    }
  } catch {}
}

function abrirCompartir(item: ItemFavorito) {
  if (item.tipo === 'file') {
    idArchivoSeleccionado.value = item.archivo.id
    compartirArchivoAbierto.value = true
  } else {
    idCarpetaSeleccionada.value = item.carpeta.id
    compartirCarpetaAbierto.value = true
  }
}

async function descargarElemento(item: ItemFavorito) {
  if (item.tipo === 'file') {
    await downloadFileService(item.archivo.id, item.archivo.nombre_original)
  } else {
    await downloadFolderService(item.carpeta.id, item.carpeta.nombre_original)
  }
}

async function mandarPapeleraSeleccion() {
  try {
    if (selectedStore.hayItems) {
      await mutatePapeleraSelected(selectedStore.itemsSeleccionados)

      if (successPapeleraSelected.value) selectedStore.reset()
    } else {
      toast.error('Selecciona items')
    }
  } catch {}
}

async function compartirSeleccion(correo: string) {
  try {
    if (selectedStore.hayItems) {
      const data = {
        correo_usuario: correo,
        items: selectedStore.itemsSeleccionados,
      }

      await mutateShareMultiple(data)

      if (successShareMultiple.value) {
        selectedStore.reset()
        compartirMultipleAbierto.value = false
      }
    } else {
      toast.error('Selecciona items')
    }
  } catch {}
}
</script>

<template>
  <div class="space-y-2">
    <div class="flex flex-col gap-4 flex-wrap justify-between sm:flex-row">
      <div class="flex gap-4 items-center">
        <ItemsBuscador v-model="busqueda" :cargando="loadingItems" :total="dataItems?.total ?? 0" />
      </div>

      <div class="flex items-center gap-4" v-if="selectedStore.hayItems">
        <DescargarSeleccionButton />

        <Button variant="outline" class="cursor-pointer" @click="compartirMultipleAbierto = true">
          <Share2 />
          Compartir
        </Button>

        <Button
          class="hover:cursor-pointer bg-red-600 hover:bg-red-700"
          @click="mandarPapeleraSeleccion"
          :disabled="pendingPapeleraSelected"
        >
          <Spinner v-if="pendingPapeleraSelected" />
          <Trash2 v-else />
          {{ pendingPapeleraSelected ? 'Eliminando...' : 'Eliminar' }}
        </Button>
      </div>
    </div>

    <CompartirArchivoDialog
      v-model:open="compartirArchivoAbierto"
      :pending="pendingCompartirArchivo"
      :reset="compartirArchivoAbierto"
      @compartir-archivo="compartirArchivo"
    />
    <CompartirCarpetaDialog
      v-model:open="compartirCarpetaAbierto"
      :pending="pendingCompartirCarpeta"
      :reset="compartirCarpetaAbierto"
      @compartir-carpeta="compartirCarpeta"
    />
    <CompartirMultipleDialog
      v-model:open="compartirMultipleAbierto"
      :pending="pendingShareMultiple"
      :reset="compartirMultipleAbierto"
      @compartir-seleccionado="compartirSeleccion"
    />

    <ItemsTabla
      :columnas="['Nombre', 'Propietario', 'Tamaño', 'Fecha Favorito', 'Acciones']"
      :cargando="loadingItems"
      :vacio="noData"
      mensaje-vacio="Tus archivos y carpetas favoritos se mostrarán aquí."
      :todos-seleccionados="todosSeleccionados"
      @seleccionar-todos="seleccionarTodos"
    >
      <TableRow
        v-for="item in dataItems?.items"
        :key="item.id"
        @click="handleNavigationDetallesCarpeta(item)"
        :class="{ 'hover:cursor-pointer': item.tipo === 'folder' }"
      >
        <TableCell class="cursor-default" @click.stop>
          <div class="flex items-center gap-4">
            <Checkbox
              class="border-neutral-400"
              :model-value="estaSeleccionado(item)"
              @update:model-value="toggleSeleccion(item)"
            />

            <Star @click.stop="toggleFavorite(item)" :size="20" fill="black" />
          </div>
        </TableCell>

        <TableCell class="font-medium">
          <ItemNombre :nombre="elementoItem(item).nombre_original" :tipo="item.tipo" />
        </TableCell>

        <TableCell class="font-medium">
          {{ elementoItem(item).nombre_usuario }}
        </TableCell>

        <TableCell class="font-medium">
          {{ item.tipo === 'file' ? formatearTamañoService(item.archivo.tamaño_bytes) : '-' }}
        </TableCell>

        <TableCell class="font-medium">
          {{ item.fecha_favorito ? formatDateService(item.fecha_favorito) : '-' }}
        </TableCell>

        <TableCell>
          <ItemAcciones>
            <DropdownMenuItem class="hover:cursor-pointer" @click="descargarElemento(item)">
              <Download />
              Descargar
            </DropdownMenuItem>

            <template v-if="esPropietario(elementoItem(item).id_usuario)">
              <DropdownMenuItem class="hover:cursor-pointer" @click="abrirCompartir(item)">
                <Share2 />
                Compartir
              </DropdownMenuItem>

              <DropdownMenuItem class="hover:cursor-pointer" @click="mandarItemPapelera(item)">
                <Trash2 />
                Eliminar
              </DropdownMenuItem>
            </template>
          </ItemAcciones>
        </TableCell>
      </TableRow>
    </ItemsTabla>
  </div>

  <ItemsPaginacion
    v-model="pagina"
    :total="dataItems?.total ?? 0"
    :limite="dataItems?.limite ?? limite"
  />
</template>
