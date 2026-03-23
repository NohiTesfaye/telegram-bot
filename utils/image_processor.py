from PIL import Image, ImageDraw, ImageFont
import os
from datetime import datetime

class IDCardGenerator:
    def __init__(self, template_path=None):
        self.template_path = template_path
        
    def create_combined_id(self, front_image_path, back_image_path, output_path):
        """
        Combine front and back images into a single ID card
        """
        try:
            # Open the two images
            front_img = Image.open(front_image_path)
            back_img = Image.open(back_image_path)
            
            # Convert to RGB if necessary
            if front_img.mode != 'RGB':
                front_img = front_img.convert('RGB')
            if back_img.mode != 'RGB':
                back_img = back_img.convert('RGB')
            
            # Resize images to have the same height (e.g., 600px)
            target_height = 600
            front_img = self.resize_image(front_img, target_height)
            back_img = self.resize_image(back_img, target_height)
            
            # Create a new blank image that can fit both images side by side
            total_width = front_img.width + back_img.width + 20  # 20px gap
            max_height = max(front_img.height, back_img.height)
            
            # Add space for border and text
            combined_img = Image.new('RGB', 
                                    (total_width + 40, max_height + 80), 
                                    'white')
            
            # Paste the images
            combined_img.paste(front_img, (20, 40))
            combined_img.paste(back_img, (front_img.width + 40, 40))
            
            # Add labels
            draw = ImageDraw.Draw(combined_img)
            
            # Try to use a font, fallback to default if not available
            try:
                font = ImageFont.truetype("arial.ttf", 24)
                small_font = ImageFont.truetype("arial.ttf", 16)
            except:
                font = ImageFont.load_default()
                small_font = ImageFont.load_default()
            
            # Add labels
            draw.text((20, 10), "FRONT", fill='black', font=font)
            draw.text((front_img.width + 40, 10), "BACK", fill='black', font=font)
            
            # Add border
            draw.rectangle([(15, 35), (front_img.width + 25, max_height + 45)], 
                          outline='black', width=2)
            draw.rectangle([(front_img.width + 35, 35), 
                          (total_width + 5, max_height + 45)], 
                          outline='black', width=2)
            
            # Add timestamp
            timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            draw.text((20, max_height + 50), f"Generated: {timestamp}", 
                     fill='gray', font=small_font)
            
            # Save the combined image
            combined_img.save(output_path, quality=95, dpi=(300, 300))
            
            return True
            
        except Exception as e:
            print(f"Error creating combined ID: {e}")
            return False
    
    def resize_image(self, image, target_height):
        """Resize image maintaining aspect ratio"""
        aspect_ratio = image.width / image.height
        target_width = int(target_height * aspect_ratio)
        return image.resize((target_width, target_height), Image.Resampling.LANCZOS)
    
    def create_printable_format(self, front_image_path, back_image_path, output_path):
        """
        Create a printable format (US Letter size) with both images
        """
        try:
            # Create a US Letter size canvas (8.5 x 11 inches at 300 DPI)
            dpi = 300
            letter_width = int(8.5 * dpi)
            letter_height = int(11 * dpi)
            
            canvas = Image.new('RGB', (letter_width, letter_height), 'white')
            
            # Open and resize images
            front_img = Image.open(front_image_path)
            back_img = Image.open(back_image_path)
            
            # Calculate size for each image (fit within half page with margins)
            max_width = int(letter_width * 0.45)
            max_height = int(letter_height * 0.45)
            
            front_img = self.resize_to_fit(front_img, max_width, max_height)
            back_img = self.resize_to_fit(back_img, max_width, max_height)
            
            # Calculate positions
            front_x = (letter_width // 2 - front_img.width) // 2
            front_y = 100
            
            back_x = letter_width // 2 + (letter_width // 2 - back_img.width) // 2
            back_y = 100
            
            # Paste images
            canvas.paste(front_img, (front_x, front_y))
            canvas.paste(back_img, (back_x, back_y))
            
            # Add labels and cut marks
            draw = ImageDraw.Draw(canvas)
            
            try:
                font = ImageFont.truetype("arial.ttf", 36)
            except:
                font = ImageFont.load_default()
            
            # Add labels
            draw.text((front_x, front_y - 50), "FRONT", fill='black', font=font)
            draw.text((back_x, back_y - 50), "BACK", fill='black', font=font)
            
            # Add cut marks at corners
            self.add_cut_marks(draw, front_x, front_y, front_img.width, front_img.height)
            self.add_cut_marks(draw, back_x, back_y, back_img.width, back_img.height)
            
            # Save
            canvas.save(output_path, dpi=(dpi, dpi))
            
            return True
            
        except Exception as e:
            print(f"Error creating printable format: {e}")
            return False
    
    def resize_to_fit(self, image, max_width, max_height):
        """Resize image to fit within max dimensions"""
        aspect_ratio = image.width / image.height
        
        if image.width > max_width:
            new_width = max_width
            new_height = int(new_width / aspect_ratio)
        else:
            new_width = image.width
            new_height = image.height
            
        if new_height > max_height:
            new_height = max_height
            new_width = int(new_height * aspect_ratio)
            
        return image.resize((new_width, new_height), Image.Resampling.LANCZOS)
    
    def add_cut_marks(self, draw, x, y, width, height):
        """Add cut marks at corners"""
        mark_length = 20
        # Top-left corner
        draw.line([(x, y - mark_length), (x, y)], fill='black', width=2)
        draw.line([(x - mark_length, y), (x, y)], fill='black', width=2)
        
        # Top-right corner
        draw.line([(x + width, y - mark_length), (x + width, y)], fill='black', width=2)
        draw.line([(x + width + mark_length, y), (x + width, y)], fill='black', width=2)
        
        # Bottom-left corner
        draw.line([(x, y + height + mark_length), (x, y + height)], fill='black', width=2)
        draw.line([(x - mark_length, y + height), (x, y + height)], fill='black', width=2)
        
        # Bottom-right corner
        draw.line([(x + width, y + height + mark_length), (x + width, y + height)], fill='black', width=2)
        draw.line([(x + width + mark_length, y + height), (x + width, y + height)], fill='black', width=2)