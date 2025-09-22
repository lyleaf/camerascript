import os
import shutil
from datetime import datetime
import pathlib
from concurrent.futures import ThreadPoolExecutor
from typing import Optional

def copy_file(file_info: tuple) -> Optional[str]:
    """
    Copies a single file to its target directory based on creation date.
    Verifies the copy using file size comparison.
    
    Args:
        file_info (tuple): Tuple containing (source_file_path, destination_dir)
    
    Returns:
        Optional[str]: Error message if any, None if successful
    """
    file_path, destination_dir = file_info
    try:
        # Get file creation time
        creation_time = datetime.fromtimestamp(file_path.stat().st_ctime)
        date_str = creation_time.strftime('%Y%m%d')
        
        # Get source file size
        source_size = file_path.stat().st_size
        
        # Find or create destination folder
        destination_dir = pathlib.Path(destination_dir)
        matching_folders = list(destination_dir.glob(f'{date_str}*'))
        
        if matching_folders:
            target_folder = matching_folders[0]
        else:
            target_folder = destination_dir / date_str
            target_folder.mkdir(exist_ok=True)
        
        # Check if file already exists
        target_file = target_folder / file_path.name
        if target_file.exists():
            # If file exists, verify if it's a complete copy using file size
            target_size = target_file.stat().st_size
            
            if source_size == target_size:
                return f"File {file_path.name} already exists in {target_folder} with matching size ({source_size} bytes), skipping..."
            else:
                # Size doesn't match, it's likely a partial copy
                os.remove(target_file)
                print(f"Found incomplete copy of {file_path.name} ({target_size} vs {source_size} bytes), replacing it...")
        
        # Copy the file
        shutil.copy2(str(file_path), str(target_file))
        
        # Verify copy was successful using file size
        target_size = target_file.stat().st_size
        
        if source_size == target_size:
            return f"Successfully copied {file_path.name} to {target_folder} (verified size: {source_size} bytes)"
        else:
            # If size doesn't match, attempt to remove the bad copy
            try:
                os.remove(target_file)
            except:
                pass
            return f"Error copying {file_path.name}: Size verification failed ({target_size} vs {source_size} bytes)"
        
    except Exception as e:
        return f"Error processing {file_path.name}: {str(e)}"

def organize_mp4_files(source_dir: str, destination_dir: str, max_workers: int = None):
    """
    Copies MP4 files from source directory into date-based folders in destination directory using parallel processing.
    
    Args:
        source_dir (str): Path to source directory containing MP4 files
        destination_dir (str): Path to destination directory where date folders will be created
        max_workers (int, optional): Maximum number of threads to use. Defaults to None (CPU count * 5)
    """
    # Ensure both directories exist
    source_dir = pathlib.Path(source_dir)
    destination_dir = pathlib.Path(destination_dir)
    print(f"Source directory: {source_dir}")
    print(f"Destination directory: {destination_dir}")
    
    # Prepare the list of files to process
    files_to_process = [(file_path, destination_dir) 
                       for file_path in source_dir.iterdir()
                       if file_path.is_file() ] # /Users/michat/Movies/originals/0
    
    # If max_workers is not specified, use CPU count * 5 as a default
    if max_workers is None:
        max_workers = os.cpu_count() * 5
    
    print(f"Found {len(files_to_process)} MP4 files to process")
    print(f"Starting parallel copy with {max_workers} workers...")
    
    # Process files in parallel
    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        import concurrent.futures  # Import here to avoid potential multiprocessing issues on Windows
        
        # Submit all copy jobs and get their futures
        future_to_file = {executor.submit(copy_file, file_info): file_info[0].name 
                         for file_info in files_to_process}
        
        # Process results as they complete
        for future in concurrent.futures.as_completed(future_to_file):
            filename = future_to_file[future]
            try:
                result = future.result()
                print(result)
            except Exception as e:
                print(f"Error processing {filename}: {str(e)}")

if __name__ ==  "__main__":
    import concurrent.futures  # Import here to avoid potential multiprocessing issues on Windows
    source_directory = "/Volumes/gopro/DCIM/101GOPRO" 
    destination_directory = "/Volumes/yilingdog/raw"
    organize_mp4_files(source_directory, destination_directory, max_workers=20)
