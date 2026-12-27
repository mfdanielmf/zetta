<script setup lang="ts">
import ItemAcciones from '@/components/items/ItemAcciones.vue'
import ItemNombre from '@/components/items/ItemNombre.vue'
import ItemsBuscador from '@/components/items/ItemsBuscador.vue'
import ItemsPaginacion from '@/components/items/ItemsPaginacion.vue'
import ItemsTabla from '@/components/items/ItemsTabla.vue'
import DescargarSeleccionButton from '@/components/multiple/DescargarSeleccionButton.vue'
import Button from '@/components/ui/button/Button.vue'
import Checkbox from '@/components/ui/checkbox/Checkbox.vue'
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuGroup,
  DropdownMenuItem,
  DropdownMenuLabel,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from '@/components/ui/dropdown-menu'
import Spinner from '@/components/ui/spinner/Spinner.vue'
import { TableCell, TableRow } from '@/components/ui/table'
import { useArrastrarItem } from '@/composables/useArrastrarItem'
import { useListadoItems } from '@/composables/useListadoItems'
import { useSeleccionItems } from '@/composables/useSeleccionItems'
import { useToggleFavoriteMultiple } from '@/queries/useFavoritesQuery'
import { useCreateFolderAnidada, useUploadFileFolder } from '@/queries/useFoldersQuery'
import { useGetFolderItems } from '@/queries/useItemsQuery'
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
import { referenciaItem, type ItemListado } from '@/utils/items'
import {
  Download,
  FolderPlus,
  GripVertical,
  Plus,
  Share2,
  Star,
  Trash2,
  Upload,
} from 'lucide-vue-next'
import { computed, defineAsyncComponent, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { toast } from 'vue-sonner'

const ArchivoDialog = defineAsyncComponent(() => import('@/components/files/ArchivoDialog.vue'))
const CrearCarpetaDialog = defineAsyncComponent(
  () => import('@/components/folders/CrearCarpetaDialog.vue'),
)
const CompartirCarpetaDialog = defineAsyncComponent(
  () => import('@/components/folders/CompartirCarpetaDialog.vue'),
)
const CompartirArchivoDialog = defineAsyncComponent(
  () => import('@/components/files/CompartirArchivoDialog.vue'),
)
const CompartirMultipleDialog = defineAsyncComponent(
  () => import('@/components/multiple/CompartirMultipleDialog.vue'),
)

const route = useRoute()
const router = useRouter()
const folderStore = useFolderStore()
const selectedStore = useSelectedStore()

const idCarpeta = computed(() => route.params.id as string)

const mutacionSubir = useUploadFileFolder()
const {
  mutateAsync: mutateCreate,
  isSuccess: successCreate,
  isPending: pendingCreate,
} = useCreateFolderAnidada()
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
  mutateAsync: mutateShareMultiple,
  isSuccess: successShareMultiple,
  isPending: pendingShareMultiple,
} = useShareMultiple()
const {
  mutateAsync: mutatePapeleraSelected,
  isSuccess: successPapeleraSelected,
  isPending: pendingPapeleraSelected,
} = useMoveSelectedTrash()
const { toggleFavorite, favoriteState } = useToggleFavoriteMultiple()

const { pagina, limite, busqueda, busquedaDebounced } = useListadoItems(idCarpeta)
const { data: listaItems, isLoading: loadingItems } = useGetFolderItems(
  idCarpeta,
  pagina,
  limite,
  busquedaDebounced,
)
const {
  dataItems: itemsOptimistas,
  arrastrado,
  permitirSoltar,
  soltarEnDestino,
  destinoActivo,
  cursor,
  salirDelDestino,
  puedeArrastrar,
  iniciarArrastre,
  terminarArrastre,
  sobreCarpeta,
  soltarEnCarpeta,
} = useArrastrarItem(listaItems)

// El arrastre solo está disponible desde Almacenamiento (no desde Favoritos)
const permiteArrastre = computed(() => route.name === 'carpeta')
const dataItems = computed(() => (permiteArrastre.value ? itemsOptimistas.value : listaItems.value))

const { todosSeleccionados, seleccionarTodos, estaSeleccionado, toggleSeleccion } =
  useSeleccionItems(() => dataItems.value?.items)

const noData = computed(() => !dataItems.value || dataItems.value.total < 1)

const carpetaSuperior = computed(() => {
  const indice = folderStore.carpetaActiva.findIndex((carpeta) => carpeta.id === idCarpeta.value)

  if (indice > 0) {
    return folderStore.carpetaActiva[indice - 1]
  }

  return undefined
})

const subirAbierto = ref<boolean>(false)
const crearAbierto = ref<boolean>(false)
const compartirCarpetaAbierto = ref<boolean>(false)
const compartirMultipleAbierto = ref<boolean>(false)
const idCarpetaSeleccionada = ref<string | null>(null)
const compartirArchivoAbierto = ref<boolean>(false)
const idArchivoSeleccionado = ref<string | null>(null)

function subirArchivo(formData: FormData) {
  return mutacionSubir.mutateAsync({
    idCarpeta: idCarpeta.value,
    data: formData,
  })
}

async function crearCarpeta(nombreCarpeta: string) {
  try {
    await mutateCreate({ idCarpetaPadre: idCarpeta.value, nombreCarpeta: nombreCarpeta })
  } catch {}

  if (successCreate.value) crearAbierto.value = false
}

function handleNavigationDetallesCarpeta(idCarpeta: string, nombreCarpeta: string) {
  folderStore.setCarpetaActiva(idCarpeta, nombreCarpeta)

  if (route.name === 'favoritos' || route.name === 'carpetaFavorita') {
    router.push({ name: 'carpetaFavorita', params: { id: idCarpeta } })
  } else {
    router.push({ name: 'carpeta', params: { id: idCarpeta } })
  }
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

function abrirCompartirCarpeta(idCarpeta: string) {
  compartirCarpetaAbierto.value = true
  idCarpetaSeleccionada.value = idCarpeta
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

function abrirCompartirArchivo(idArchivo: string) {
  compartirArchivoAbierto.value = true
  idArchivoSeleccionado.value = idArchivo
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

async function mandarItemPapelera(item: ItemListado) {
  try {
    await mutatePapeleraSelected([referenciaItem(item)])
  } catch {}
}
</script>

<template>
  <div class="space-y-2">
    <div class="flex flex-col gap-4 flex-wrap justify-between sm:flex-row">
      <div class="flex items-center gap-4">
        <DropdownMenu>
          <DropdownMenuTrigger as-child>
            <Button variant="outline" class="hover:cursor-pointer">
              <Plus />
              Añadir
            </Button>
          </DropdownMenuTrigger>
          <DropdownMenuContent class="w-56" align="start">
            <DropdownMenuLabel>Archivos</DropdownMenuLabel>
            <DropdownMenuGroup>
              <DropdownMenuItem class="hover:cursor-pointer" @click="subirAbierto = true">
                <Upload />
                Subir archivos
              </DropdownMenuItem>
            </DropdownMenuGroup>
            <DropdownMenuSeparator />
            <DropdownMenuLabel>Organización</DropdownMenuLabel>
            <DropdownMenuGroup>
              <DropdownMenuItem class="hover:cursor-pointer" @click="crearAbierto = true">
                <FolderPlus />
                Crear carpeta
              </DropdownMenuItem>
            </DropdownMenuGroup>
          </DropdownMenuContent>
        </DropdownMenu>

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

    <ArchivoDialog v-model:open="subirAbierto" :subir="subirArchivo" />
    <CompartirArchivoDialog
      v-model:open="compartirArchivoAbierto"
      :pending="pendingCompartirArchivo"
      :reset="compartirArchivoAbierto"
      @compartir-archivo="compartirArchivo"
    />
    <CrearCarpetaDialog
      v-model:open="crearAbierto"
      @crear-carpeta="crearCarpeta"
      :pending="pendingCreate"
      :reset="crearAbierto"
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

    <div v-if="permiteArrastre && arrastrado" class="flex flex-wrap gap-2">
      <div
        v-if="carpetaSuperior"
        class="rounded-md border border-dashed px-3 py-2 text-sm"
        :class="{ 'bg-sky-100 dark:bg-sky-950': destinoActivo === carpetaSuperior.id }"
        @dragover="permitirSoltar($event, carpetaSuperior.id)"
        @dragleave="salirDelDestino($event, carpetaSuperior.id)"
        @drop="soltarEnDestino($event, carpetaSuperior.id)"
      >
        Soltar en {{ carpetaSuperior.nombre }}
      </div>
      <div
        class="rounded-md border border-dashed px-3 py-2 text-sm"
        :class="{ 'bg-sky-100 dark:bg-sky-950': destinoActivo === null }"
        @dragover="permitirSoltar($event, null)"
        @dragleave="salirDelDestino($event, null)"
        @drop="soltarEnDestino($event, null)"
      >
        Soltar en la raíz de Almacenamiento
      </div>
    </div>

    <Teleport to="body">
      <span
        aria-hidden="true"
        class="pointer-events-none fixed z-50 -mt-3 -translate-x-1/2 -translate-y-full rounded-full bg-black px-3 py-1 text-xs font-medium whitespace-nowrap text-white shadow-sm transition-[opacity,visibility] duration-150 ease-out motion-reduce:transition-none"
        :class="
          permiteArrastre && destinoActivo !== undefined
            ? 'visible opacity-100'
            : 'invisible opacity-0'
        "
        :style="{ left: cursor.x + 'px', top: cursor.y + 'px' }"
      >
        Suelta aquí para mover
      </span>
    </Teleport>

    <ItemsTabla
      :columnas="['Nombre', 'Propietario', 'Tamaño', 'Fecha Subida', 'Acciones']"
      :cargando="loadingItems"
      :vacio="noData"
      mensaje-vacio="Esta carpeta no tiene contenido."
      :todos-seleccionados="todosSeleccionados"
      @seleccionar-todos="seleccionarTodos"
    >
      <TableRow
        v-for="item in dataItems?.items"
        :key="item.id"
        @click="
          item.tipo === 'folder'
            ? handleNavigationDetallesCarpeta(item.id, item.nombre_original)
            : null
        "
        :class="{
          'hover:cursor-pointer': item.tipo === 'folder',
          'bg-sky-100 hover:bg-sky-100 dark:bg-sky-950 dark:hover:bg-sky-950':
            permiteArrastre && destinoActivo === item.id,
        }"
        @dragover="permiteArrastre && sobreCarpeta($event, item)"
        @dragleave="permiteArrastre && salirDelDestino($event, item.id)"
        @drop="permiteArrastre && soltarEnCarpeta($event, item)"
      >
        <TableCell class="cursor-default" @click.stop>
          <div class="flex items-center gap-4">
            <span
              v-if="permiteArrastre && puedeArrastrar(item)"
              class="group/arrastre relative inline-flex text-muted-foreground"
              @click.stop
            >
              <span
                class="inline-flex cursor-grab active:cursor-grabbing"
                draggable="true"
                @dragstart="iniciarArrastre($event, item)"
                @dragend="terminarArrastre"
              >
                <GripVertical :size="18" />
              </span>
              <span
                class="pointer-events-none absolute top-1/2 left-full z-10 ml-2 hidden -translate-y-1/2 rounded bg-popover px-2 py-1 text-xs whitespace-nowrap text-popover-foreground shadow-sm group-hover/arrastre:block"
              >
                Arrastra para mover
              </span>
            </span>
            <Checkbox
              class="border-neutral-400"
              :model-value="estaSeleccionado(item)"
              @update:model-value="toggleSeleccion(item)"
            />

            <Star
              @click.stop="toggleFavorite(item)"
              :size="20"
              :fill="favoriteState(item) ? 'black' : 'transparent'"
            />
          </div>
        </TableCell>

        <TableCell class="font-medium">
          <ItemNombre :nombre="item.nombre_original" :tipo="item.tipo" />
        </TableCell>

        <TableCell class="font-medium">
          {{ item.nombre_usuario }}
        </TableCell>

        <TableCell class="font-medium">
          {{ item.tipo === 'file' ? formatearTamañoService(item.tamaño_bytes) : '-' }}
        </TableCell>

        <TableCell class="font-medium">
          {{ formatDateService(item.fecha_creacion) }}
        </TableCell>

        <TableCell>
          <ItemAcciones>
            <DropdownMenuItem
              class="hover:cursor-pointer"
              @click="
                item.tipo === 'folder'
                  ? downloadFolderService(item.id, item.nombre_original)
                  : downloadFileService(item.id, item.nombre_original)
              "
            >
              <Download />
              Descargar
            </DropdownMenuItem>
            <template v-if="esPropietario(item.id_usuario)">
              <DropdownMenuItem
                class="hover:cursor-pointer"
                @click="
                  item.tipo === 'folder'
                    ? abrirCompartirCarpeta(item.id)
                    : abrirCompartirArchivo(item.id)
                "
              >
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
