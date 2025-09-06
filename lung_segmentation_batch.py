#!/usr/bin/env python3
"""
Script para processar todos os slices DICOM individualmente com segmentação
"""

import os
import sys
import numpy as np
import SimpleITK as sitk
from PIL import Image
from lungmask import LMInferer, utils

def process_dicom_slices(input_folder, output_folder, model_name="R231"):
    """
    Processa cada slice DICOM individualmente e gera JPGs segmentados
    """
    
    # Criar pastas de saída organizadas
    original_folder = os.path.join(output_folder, "original")
    segmented_folder = os.path.join(output_folder, "segmented")
    overlay_folder = os.path.join(output_folder, "overlay")
    
    os.makedirs(original_folder, exist_ok=True)
    os.makedirs(segmented_folder, exist_ok=True)
    os.makedirs(overlay_folder, exist_ok=True)
    
    # Listar arquivos DICOM
    dicom_files = []
    for root, dirs, files in os.walk(input_folder):
        for file in files:
            if file.lower().endswith('.dcm'):
                full_path = os.path.join(root, file)
                dicom_files.append(full_path)
    
    if not dicom_files:
        print("Nenhum arquivo DICOM encontrado!")
        return
    
    print(f"Encontrados {len(dicom_files)} arquivos DICOM")
    
    # Ordenar por nome para manter sequência
    dicom_files.sort()
    
    # Carregar todos os slices como volume
    try:
        # Carregar primeiro arquivo para obter informações
        first_image = utils.load_input_image(dicom_files[0])
        
        # Se for um único slice, processar individualmente
        if len(dicom_files) == 1:
            print("Processando arquivo único...")
            process_single_slice(dicom_files[0], output_folder, model_name)
            return
        
        # Para volumes, carregar todos os slices
        print("Carregando volume completo...")
        volume_array = []
        for dcm_file in dicom_files:
            try:
                image = utils.load_input_image(dcm_file)
                array = sitk.GetArrayFromImage(image)
                if len(array.shape) == 3:
                    volume_array.append(array[0])
                else:
                    volume_array.append(array)
            except Exception as e:
                print(f"Erro ao carregar {dcm_file}: {e}")
                continue
        
        volume = np.stack(volume_array, axis=0)
        print(f"Volume carregado: {volume.shape}")
        
        # Criar volume 3D para segmentação
        volume_3d = sitk.GetImageFromArray(volume)
        
        # Realizar segmentação completa
        print("Realizando segmentação completa...")
        inferer = LMInferer(modelname=model_name)
        mask = inferer.apply(volume_3d)
        
        # Processar cada slice individualmente
        print("Processando slices individuais...")
        for i in range(volume.shape[0]):
            if i < len(dicom_files):
                slice_file = dicom_files[i]
                slice_image = volume[i]
                slice_mask = mask[i] if len(mask.shape) == 3 else mask
                
                # Normalizar imagem
                slice_image = np.clip(slice_image, -1000, 1000)
                slice_image = ((slice_image + 1000) / 2000 * 255).astype(np.uint8)
                
                # Criar imagens
                base_name = f"slice_{i+1:03d}"
                
                # Imagem original
                original_img = Image.fromarray(slice_image, mode='L')
                original_path = os.path.join(original_folder, f"{base_name}.jpg")
                original_img.save(original_path)
                
                # Imagem com segmentação colorida
                colored = np.stack([slice_image] * 3, axis=-1)
                colored[slice_mask == 1] = [255, 0, 0]    # Pulmão direito - vermelho
                colored[slice_mask == 2] = [0, 0, 255]    # Pulmão esquerdo - azul
                
                segmented_img = Image.fromarray(colored.astype(np.uint8))
                segmented_path = os.path.join(segmented_folder, f"{base_name}.jpg")
                segmented_img.save(segmented_path)
                
                # Overlay translúcido
                original_rgb = Image.fromarray(np.stack([slice_image]*3, axis=-1).astype(np.uint8))
                overlay = Image.blend(original_rgb, segmented_img, 0.4)
                overlay_path = os.path.join(overlay_folder, f"{base_name}.jpg")
                overlay.save(overlay_path)
                
                print(f"✓ Processado slice {i+1}/{volume.shape[0]}")
        
        print(f"\n✓ Processamento completo!")
        print(f"  Total de slices: {volume.shape[0]}")
        print(f"  Pasta de saída: {output_folder}")
        
    except Exception as e:
        print(f"Erro ao processar volume: {e}")
        print("Tentando processar arquivos individualmente...")
        
        # Fallback: processar cada arquivo individualmente
        for i, dcm_file in enumerate(dicom_files):
            try:
                process_single_slice(dcm_file, output_folder, model_name, i+1)
            except Exception as e:
                print(f"Erro ao processar {dcm_file}: {e}")

def process_single_slice(dicom_path, output_folder, model_name="R231", index=None):
    """
    Processa um único slice DICOM
    """
    try:
        # Criar pastas de saída organizadas
        original_folder = os.path.join(output_folder, "original")
        segmented_folder = os.path.join(output_folder, "segmented")
        overlay_folder = os.path.join(output_folder, "overlay")
        
        os.makedirs(original_folder, exist_ok=True)
        os.makedirs(segmented_folder, exist_ok=True)
        os.makedirs(overlay_folder, exist_ok=True)
        
        # Carregar imagem DICOM
        input_image = utils.load_input_image(dicom_path)
        image_array = sitk.GetArrayFromImage(input_image)
        
        # Garantir que é 2D
        if len(image_array.shape) == 3:
            image_2d = image_array[0] if image_array.shape[0] == 1 else image_array[0]
        else:
            image_2d = image_array
        
        # Normalizar
        image_2d = np.clip(image_2d, -1000, 1000)
        image_2d = ((image_2d + 1000) / 2000 * 255).astype(np.uint8)
        
        # Segmentação
        inferer = LMInferer(modelname=model_name)
        
        if len(image_array.shape) == 3:
            image_3d = input_image
        else:
            image_3d = sitk.GetImageFromArray(np.expand_dims(image_array, axis=0))
        
        mask = inferer.apply(image_3d)
        mask_2d = mask[0] if len(mask.shape) == 3 else mask
        
        # Criar imagens
        if index is None:
            base_name = os.path.splitext(os.path.basename(dicom_path))[0]
        else:
            base_name = f"slice_{index:03d}"
        
        # Imagem original
        original_img = Image.fromarray(image_2d, mode='L')
        original_path = os.path.join(original_folder, f"{base_name}.jpg")
        original_img.save(original_path)
        
        # Imagem segmentada
        colored = np.stack([image_2d] * 3, axis=-1)
        colored[mask_2d == 1] = [255, 0, 0]    # Pulmão direito - vermelho
        colored[mask_2d == 2] = [0, 0, 255]    # Pulmão esquerdo - azul
        
        segmented_img = Image.fromarray(colored.astype(np.uint8))
        segmented_path = os.path.join(segmented_folder, f"{base_name}.jpg")
        segmented_img.save(segmented_path)
        
        # Overlay
        original_rgb = Image.fromarray(np.stack([image_2d]*3, axis=-1).astype(np.uint8))
        overlay = Image.blend(original_rgb, segmented_img, 0.4)
        overlay_path = os.path.join(overlay_folder, f"{base_name}.jpg")
        overlay.save(overlay_path)
        
        return True
        
    except Exception as e:
        print(f"Erro ao processar slice: {e}")
        return False

if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="Processar todos os slices DICOM")
    parser.add_argument("input", help="Pasta com arquivos DICOM")
    parser.add_argument("--output", default="segmented_slices", 
                       help="Pasta de saída (padrão: segmented_slices)")
    parser.add_argument("--model", default="R231", 
                       choices=["R231", "LTRCLobes", "R231CovidWeb"],
                       help="Modelo de segmentação")
    
    args = parser.parse_args()
    
    if not os.path.exists(args.input):
        print(f"Pasta não encontrada: {args.input}")
        sys.exit(1)
    
    process_dicom_slices(args.input, args.output, args.model)