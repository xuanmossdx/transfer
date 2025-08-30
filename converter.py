#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
文件编码转换器 (File Encoding Converter)

这个脚本用于自动将指定文件夹及其子文件夹中的代码文件转换为UTF-8编码。
它提供了一个简单的图形用户界面，允许用户选择需要处理的文件夹。
支持多种常见的代码文件类型，并会保存详细的转换日志。

作者: [您的名字]
版本: 1.0.0
"""

# 导入必要的库
import tkinter as tk  # 用于创建图形用户界面
from tkinter import filedialog, messagebox, ttk  # 用于文件对话框、消息框和主题控件
import os  # 用于文件系统操作
import logging  # 用于记录日志
import sys  # 用于系统相关操作
import time  # 用于时间相关操作
import threading  # 用于多线程处理

# 尝试导入chardet库，如果不存在则提供安装指导
try:
    import chardet  # 用于检测文件的编码
    HAS_CHARDET = True
except ImportError:
    HAS_CHARDET = False
    print("未找到'chardet'库。这个库是文件编码检测所必需的。")
    print("请运行以下命令安装chardet：")
    print("pip install chardet")
    # 如果在图形环境中，尝试显示一个消息框
    try:
        tk.messagebox.showerror(
            "缺少依赖",
            "未找到'chardet'库，该库是必需的。\n\n"
            "请运行以下命令安装:\n"
            "pip install chardet\n\n"
            "安装后重新运行此程序。"
        )
    except:
        pass
    
    # 如果不是作为模块导入，则退出程序
    if __name__ == "__main__":
        sys.exit(1)

# 设置日志记录
# 配置日志格式和级别，方便调试和跟踪程序运行
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    datefmt='%Y-%m-%d %H:%M:%S'
)

# 定义支持的代码文件扩展名
# 这些扩展名将被视为代码文件，进行编码转换
CODE_FILE_EXTENSIONS = {
    # Python相关文件
    '.py', '.pyw', '.pyx', '.pxi', '.pxd',
    
    # Java相关文件
    '.java', '.jar', '.jsp', '.jspx',
    
    # JavaScript/Web相关文件
    '.js', '.jsx', '.ts', '.tsx',
    '.html', '.htm', '.xhtml', '.shtml',
    '.css', '.scss', '.less', '.sass',
    '.vue', '.svelte', '.angular',
    
    # C/C++相关文件
    '.c', '.cpp', '.cc', '.cxx',
    '.h', '.hpp', '.hxx', '.hh',
    
    # C#相关文件
    '.cs', '.cshtml', '.csx',
    
    # 其他编程语言
    '.go', '.rs',  # Go和Rust
    '.php', '.php4', '.php5', '.phtml',  # PHP
    '.rb', '.erb', '.rake',  # Ruby
    '.swift', '.m', '.mm',  # Swift和Objective-C
    
    # 配置和数据文件
    '.xml', '.xsl', '.xsd',
    '.json', '.jsonc', '.json5',
    '.yml', '.yaml',
    '.toml', '.ini',
    
    # 文档和脚本文件
    '.md', '.markdown',
    '.sql',
    '.sh', '.bash', '.zsh',
    '.bat', '.cmd',
    '.ps1', '.psm1',
}


def detect_encoding(file_path):
    """
    检测文件的编码。
    
    如果安装了chardet库，使用它进行检测，否则尝试使用一些常见编码进行解码测试。
    
    参数:
        file_path (str): 文件路径
        
    返回:
        tuple: (编码名称, 置信度)
    """
    # 读取文件内容
    try:
        with open(file_path, 'rb') as f:
            raw_data = f.read()
            if not raw_data:
                return None, 0  # 空文件
                
        # 如果有chardet库，使用它进行检测
        if HAS_CHARDET:
            result = chardet.detect(raw_data)
            return result['encoding'], result['confidence']
        
        # 否则，尝试使用一些常见编码进行解码测试
        encodings_to_try = ['utf-8', 'ascii', 'iso-8859-1', 'gbk', 'gb2312', 'big5', 'shift_jis']
        for enc in encodings_to_try:
            try:
                raw_data.decode(enc)
                return enc, 0.9  # 假设有较高的置信度
            except UnicodeDecodeError:
                continue
        
        # 如果都失败了，假定是某种未知的二进制格式
        return None, 0
        
    except IOError as e:
        logging.error(f"无法读取文件 {file_path}: {e}")
        return None, 0


def convert_file_to_utf8(file_path):
    """
    检测文件当前编码并将其转换为UTF-8编码（如果需要）。
    
    参数:
        file_path (str): 要处理的文件的路径
        
    返回:
        bool: 转换是否成功
    """
    try:
        # 检查文件是否存在
        if not os.path.exists(file_path):
            logging.error(f"文件不存在: {file_path}")
            return False
            
        # 检查文件是否可读
        if not os.access(file_path, os.R_OK):
            logging.error(f"没有权限读取文件: {file_path}")
            return False
            
        # 以二进制方式读取文件内容
        with open(file_path, 'rb') as f:
            raw_data = f.read()
            
            # 跳过空文件
            if not raw_data:
                logging.info(f"跳过空文件: {file_path}")
                return True
        
        # 使用自定义函数检测文件的编码
        detected_encoding, confidence = detect_encoding(file_path)
        
        # 如果无法检测到编码，则跳过
        if detected_encoding is None:
            logging.warning(f"无法检测到文件编码: {file_path}，跳过处理")
            return False
            
        # 规范化编码名称（统一为小写）
        detected_encoding = detected_encoding.lower()
        
        # 记录检测到的编码和置信度
        logging.info(f"文件: {file_path}, 检测编码: {detected_encoding}, 置信度: {confidence:.2f}")
        
        # 如果编码不是UTF-8，则进行转换
        if detected_encoding != 'utf-8' and detected_encoding != 'ascii':
            logging.info(f"正在将文件 {file_path} 从 {detected_encoding} 转换为 UTF-8")
            try:
                # 使用检测到的编码解码内容，然后以UTF-8编码写回
                text = raw_data.decode(detected_encoding)
                
                # 创建备份文件（可选）
                # backup_path = file_path + ".bak"
                # with open(backup_path, 'wb') as f:
                #     f.write(raw_data)
                # logging.info(f"已创建备份文件: {backup_path}")
                
                # 以UTF-8编码写回文件
                with open(file_path, 'w', encoding='utf-8') as f:
                    f.write(text)
                    
                logging.info(f"成功将文件 {file_path} 转换为 UTF-8")
                return True
                
            except (UnicodeDecodeError, UnicodeEncodeError) as e:
                logging.error(f"转换文件 {file_path} 时发生编码错误: {e}")
                return False
        else:
            # 文件已经是UTF-8或ASCII编码（ASCII是UTF-8的子集）
            logging.info(f"文件 {file_path} 已经是 UTF-8/ASCII 编码，无需转换")
            return True

    except IOError as e:
        # 处理输入/输出错误
        logging.error(f"处理文件 {file_path} 时发生IO错误: {e}")
        return False
    except Exception as e:
        # 处理其他未预期的错误
        logging.error(f"处理文件 {file_path} 时发生未知错误: {e}")
        return False








def main():
    """
    程序的主函数，创建和运行图形用户界面。
    提供完整的操作功能，包括文件夹选择、过滤选项和进度显示。
    """
    # 检查是否有chardet模块，如果没有则显示警告
    if not HAS_CHARDET:
        logging.warning("未检测到'chardet'库。编码检测将使用基本方法，可能不够准确。")
    
    # 创建主窗口
    root = tk.Tk()
    root.title("代码文件 UTF-8 转换器")
    # 设置窗口大小和位置（宽x高+x+y）
    root.geometry("680x580+300+150")
    # 设置最小窗口大小
    root.minsize(680, 580)
    
    # 全局变量存储选项
    current_folder = tk.StringVar()
    include_subfolders = tk.BooleanVar(value=True)
    create_backups = tk.BooleanVar(value=False)
    custom_extensions = tk.StringVar()
    
    # 创建主框架
    main_frame = tk.Frame(root, padx=20, pady=20)
    main_frame.pack(fill=tk.BOTH, expand=True)
    
    # 创建顶部框架
    top_frame = tk.Frame(main_frame)
    top_frame.pack(fill=tk.X, pady=(0, 15))
    
    # 创建标题标签
    title_label = tk.Label(
        top_frame, 
        text="代码文件 UTF-8 编码转换工具",
        font=("Arial", 16, "bold")
    )
    title_label.pack(side=tk.LEFT)
    
    # 如果没有安装chardet，显示警告图标
    if not HAS_CHARDET:
        warning_icon = tk.Label(
            top_frame,
            text="⚠️",
            font=("Arial", 16),
            fg="orange"
        )
        warning_icon.pack(side=tk.RIGHT)
        
        # 添加提示
        warning_text = "未安装'chardet'库，编码检测可能不准确。\n请运行: pip install chardet"
        warning_icon.bind("<Enter>", lambda event: show_tooltip(event, warning_text, warning_icon))
        warning_icon.bind("<Leave>", lambda event: hide_tooltip())
    
    # 创建一个选项卡控件
    notebook = ttk.Notebook(main_frame)
    notebook.pack(fill=tk.BOTH, expand=True, pady=(0, 10))
    
    # ==================== 基本选项卡 ====================
    basic_tab = ttk.Frame(notebook)
    notebook.add(basic_tab, text=" 基本设置 ")
    
    # 文件夹选择框架
    folder_frame = ttk.LabelFrame(basic_tab, text="选择文件夹", padding=10)
    folder_frame.pack(fill=tk.X, pady=(10, 5))
    
    # 显示当前选择的文件夹
    folder_entry = ttk.Entry(folder_frame, textvariable=current_folder, width=50)
    folder_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 5))
    
    # 浏览按钮
    def browse_folder():
        folder = filedialog.askdirectory(title="选择要转换的文件夹")
        if folder:
            current_folder.set(folder)
    
    browse_button = ttk.Button(folder_frame, text="浏览...", command=browse_folder)
    browse_button.pack(side=tk.RIGHT)
    
    # 创建选项框架
    options_frame = ttk.LabelFrame(basic_tab, text="转换选项", padding=10)
    options_frame.pack(fill=tk.X, pady=5)
    
    # 子文件夹选项
    subfolder_check = ttk.Checkbutton(
        options_frame, 
        text="包括子文件夹", 
        variable=include_subfolders
    )
    subfolder_check.pack(anchor=tk.W, pady=(0, 5))
    
    # 备份选项
    backup_check = ttk.Checkbutton(
        options_frame, 
        text="创建备份文件 (.bak)", 
        variable=create_backups
    )
    backup_check.pack(anchor=tk.W, pady=(0, 5))
    
    # 支持的文件类型框架
    file_types_frame = ttk.LabelFrame(basic_tab, text="支持的文件类型", padding=10)
    file_types_frame.pack(fill=tk.BOTH, expand=True, pady=5)
    
    # 创建一个文本框来显示支持的文件类型
    file_types_text = tk.Text(file_types_frame, height=8, wrap=tk.WORD)
    file_types_text.pack(fill=tk.BOTH, expand=True)
    
    # 将支持的扩展名分组插入到文本框中
    extensions_by_group = {
        "Python": [".py", ".pyw", ".pyx", ".pxi", ".pxd"],
        "Java": [".java", ".jar", ".jsp", ".jspx"],
        "网页/JavaScript": [".js", ".jsx", ".ts", ".tsx", ".html", ".htm", ".css", ".vue"],
        "C/C++": [".c", ".cpp", ".cc", ".h", ".hpp"],
        "C#": [".cs", ".cshtml", ".csx"],
        "其他语言": [".go", ".php", ".rb", ".swift", ".sql"],
        "配置文件": [".xml", ".json", ".yml", ".yaml", ".toml", ".ini"],
        "文档/脚本": [".md", ".sh", ".bat", ".ps1"]
    }
    
    for group, exts in extensions_by_group.items():
        file_types_text.insert(tk.END, f"{group}: ", "bold")
        file_types_text.insert(tk.END, f"{', '.join(exts)}\n")
    
    file_types_text.tag_configure("bold", font=("Arial", 9, "bold"))
    file_types_text.config(state=tk.DISABLED)  # 使文本框只读
    
    # 自定义扩展名框架
    custom_ext_frame = ttk.Frame(basic_tab, padding=5)
    custom_ext_frame.pack(fill=tk.X, pady=(0, 5))
    
    custom_ext_label = ttk.Label(custom_ext_frame, text="添加自定义文件扩展名 (用逗号分隔):")
    custom_ext_label.pack(side=tk.LEFT, padx=(0, 5))
    
    custom_ext_entry = ttk.Entry(custom_ext_frame, textvariable=custom_extensions)
    custom_ext_entry.pack(side=tk.LEFT, fill=tk.X, expand=True)
    
    # ==================== 高级选项卡 ====================
    advanced_tab = ttk.Frame(notebook)
    notebook.add(advanced_tab, text=" 高级设置 ")
    
    # 编码检测设置
    encoding_frame = ttk.LabelFrame(advanced_tab, text="编码检测设置", padding=10)
    encoding_frame.pack(fill=tk.X, pady=5)
    
    # 显示检测库信息
    if HAS_CHARDET:
        encoding_info = f"当前使用 chardet {chardet.__version__} 进行编码检测"
        encoding_status = "正常"
        status_color = "green"
    else:
        encoding_info = "未安装 chardet 库，将使用基本检测方法"
        encoding_status = "受限"
        status_color = "orange"
    
    encoding_label = ttk.Label(encoding_frame, text=encoding_info)
    encoding_label.pack(anchor=tk.W, pady=(0, 5))
    
    status_frame = ttk.Frame(encoding_frame)
    status_frame.pack(fill=tk.X)
    
    status_label1 = ttk.Label(status_frame, text="检测状态: ")
    status_label1.pack(side=tk.LEFT)
    
    status_label2 = ttk.Label(status_frame, text=encoding_status, foreground=status_color)
    status_label2.pack(side=tk.LEFT)
    
    if not HAS_CHARDET:
        install_button = ttk.Button(
            encoding_frame, 
            text="安装 chardet", 
            command=lambda: os.system("pip install chardet && python " + sys.argv[0])
        )
        install_button.pack(pady=(5, 0))
    
    # 日志设置
    log_frame = ttk.LabelFrame(advanced_tab, text="日志设置", padding=10)
    log_frame.pack(fill=tk.X, pady=5)
    
    log_level_var = tk.StringVar(value="INFO")
    log_level_label = ttk.Label(log_frame, text="日志级别:")
    log_level_label.pack(side=tk.LEFT, padx=(0, 5))
    
    log_level_combo = ttk.Combobox(
        log_frame, 
        textvariable=log_level_var, 
        values=["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"],
        state="readonly",
        width=10
    )
    log_level_combo.pack(side=tk.LEFT)
    
    def change_log_level(event):
        level = getattr(logging, log_level_var.get())
        logging.getLogger().setLevel(level)
        logging.info(f"日志级别已更改为: {log_level_var.get()}")
    
    log_level_combo.bind("<<ComboboxSelected>>", change_log_level)
    
    # ==================== 操作按钮和状态区域 ====================
    button_frame = ttk.Frame(main_frame)
    button_frame.pack(fill=tk.X, pady=(5, 10))
    
    # 转换按钮
    def start_conversion_with_options():
        folder = current_folder.get().strip()
        if not folder:
            messagebox.showinfo("提示", "请先选择一个文件夹。")
            return
        
        if not os.path.isdir(folder):
            messagebox.showerror("错误", f"路径不是有效的文件夹: {folder}")
            return
        
        # 获取其他选项
        use_subfolders = include_subfolders.get()
        backup_files = create_backups.get()
        extra_exts = custom_extensions.get().strip()
        
        # 处理自定义扩展名
        if extra_exts:
            exts = [ext.strip() for ext in extra_exts.split(',')]
            exts = [ext if ext.startswith('.') else '.' + ext for ext in exts]
            temp_extensions = CODE_FILE_EXTENSIONS.copy()
            temp_extensions.update(exts)
        else:
            temp_extensions = CODE_FILE_EXTENSIONS
        
        # 禁用界面控件
        for widget in [browse_button, convert_button, reset_button]:
            widget.config(state=tk.DISABLED)
        
        # 开始转换
        # 使用线程避免UI冻结
        def conversion_thread():
            nonlocal folder, use_subfolders, backup_files, temp_extensions
            
            # 清空进度区域
            progress_text.config(state=tk.NORMAL)
            progress_text.delete(1.0, tk.END)
            progress_text.config(state=tk.DISABLED)
            
            # 设置日志处理
            text_handler = TextHandler(progress_text)
            text_handler.setFormatter(logging.Formatter('%(asctime)s - %(levelname)s - %(message)s', '%H:%M:%S'))
            logging.getLogger().addHandler(text_handler)
            
            # 设置日志文件
            start_time = time.strftime("%Y%m%d_%H%M%S")
            log_file_path = os.path.join(folder, f'conversion_log_{start_time}.txt')
            file_handler = logging.FileHandler(log_file_path, mode='w', encoding='utf-8')
            file_handler.setFormatter(logging.Formatter('%(asctime)s - %(levelname)s - %(message)s'))
            logging.getLogger().addHandler(file_handler)
            
            try:
                # 记录开始处理的信息
                logging.info(f"开始处理文件夹: {folder}")
                logging.info(f"选项: 包括子文件夹={use_subfolders}, 创建备份={backup_files}")
                logging.info(f"支持的文件扩展名: {', '.join(sorted(temp_extensions))}")
                
                # 初始化计数器
                total_files = 0
                converted_files = 0
                skipped_files = 0
                error_files = 0
                
                # 开始计时
                start = time.time()
                
                # 遍历文件夹
                for root, dirs, files in os.walk(folder):
                    # 如果不包括子文件夹且已经不是顶层文件夹，则跳过
                    if not use_subfolders and root != folder:
                        continue
                        
                    for file in files:
                        # 获取文件路径和扩展名
                        file_path = os.path.join(root, file)
                        _, file_extension = os.path.splitext(file.lower())
                        
                        # 检查文件扩展名是否在支持的列表中
                        if file_extension in temp_extensions:
                            total_files += 1
                            
                            # 创建备份文件
                            if backup_files:
                                try:
                                    backup_path = file_path + ".bak"
                                    with open(file_path, 'rb') as src, open(backup_path, 'wb') as dst:
                                        dst.write(src.read())
                                    logging.info(f"已创建备份文件: {backup_path}")
                                except Exception as e:
                                    logging.error(f"创建备份文件失败: {e}")
                            
                            # 尝试转换文件
                            result = convert_file_to_utf8(file_path)
                            
                            # 更新计数器
                            if result:
                                converted_files += 1
                            else:
                                error_files += 1
                        else:
                            skipped_files += 1
                
                # 计算处理时间
                elapsed_time = time.time() - start
                
                # 记录结束信息
                logging.info("转换过程完成！")
                logging.info(f"总处理时间: {elapsed_time:.2f}秒")
                logging.info(f"检查的文件总数: {total_files + skipped_files}")
                logging.info(f"处理的代码文件数: {total_files}")
                logging.info(f"成功转换的文件数: {converted_files}")
                logging.info(f"出错的文件数: {error_files}")
                logging.info(f"跳过的非代码文件数: {skipped_files}")
                
                # 显示完成消息
                messagebox.showinfo(
                    "完成", 
                    f"转换完成！\n"
                    f"处理的代码文件: {total_files}\n"
                    f"成功转换: {converted_files}\n"
                    f"出错: {error_files}\n\n"
                    f"详细日志已保存到:\n{log_file_path}"
                )
                
            except Exception as e:
                logging.error(f"在处理文件夹时发生错误: {e}")
                messagebox.showerror("错误", f"在处理文件夹时发生错误:\n{e}")
            
            finally:
                # 移除处理程序
                logging.getLogger().removeHandler(text_handler)
                logging.getLogger().removeHandler(file_handler)
                
                # 重新启用按钮
                root.after(0, lambda: enable_buttons())
        
        # 启用按钮的函数
        def enable_buttons():
            for widget in [browse_button, convert_button, reset_button]:
                widget.config(state=tk.NORMAL)
        
        # 启动转换线程
        thread = threading.Thread(target=conversion_thread)
        thread.daemon = True
        thread.start()
    
    convert_button = ttk.Button(
        button_frame,
        text="开始转换",
        command=start_conversion_with_options
    )
    convert_button.pack(side=tk.LEFT, padx=(0, 5))
    
    # 重置按钮
    def reset_all():
        current_folder.set("")
        include_subfolders.set(True)
        create_backups.set(False)
        custom_extensions.set("")
        progress_text.config(state=tk.NORMAL)
        progress_text.delete(1.0, tk.END)
        progress_text.config(state=tk.DISABLED)
    
    reset_button = ttk.Button(
        button_frame,
        text="重置",
        command=reset_all
    )
    reset_button.pack(side=tk.LEFT)
    
    # 退出按钮
    exit_button = ttk.Button(
        button_frame,
        text="退出",
        command=root.destroy
    )
    exit_button.pack(side=tk.RIGHT)
    
    # 进度显示区域
    progress_frame = ttk.LabelFrame(main_frame, text="处理进度和日志")
    progress_frame.pack(fill=tk.BOTH, expand=True)
    
    # 创建文本框和滚动条
    progress_text = tk.Text(progress_frame, height=10, wrap=tk.WORD)
    scrollbar = ttk.Scrollbar(progress_frame, orient="vertical", command=progress_text.yview)
    progress_text.configure(yscrollcommand=scrollbar.set)
    
    scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
    progress_text.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
    
    # 初始化为只读
    progress_text.config(state=tk.DISABLED)
    
    # 创建状态栏
    status_frame = ttk.Frame(main_frame, relief=tk.SUNKEN)
    status_frame.pack(fill=tk.X, pady=(5, 0))
    
    chardet_status = f"chardet {chardet.__version__}" if HAS_CHARDET else "chardet 未安装"
    status_label = ttk.Label(
        status_frame,
        text=f"就绪 | Python {sys.version.split()[0]} | {chardet_status}"
    )
    status_label.pack(side=tk.LEFT, padx=5, pady=2)
    
    # 添加工具提示功能
    tooltip_window = None
    
    def show_tooltip(event, text, widget):
        global tooltip_window
        x, y, _, _ = widget.bbox("insert")
        x += widget.winfo_rootx() + 25
        y += widget.winfo_rooty() + 25
        
        # 创建工具提示窗口
        tooltip_window = tk.Toplevel(widget)
        tooltip_window.wm_overrideredirect(True)
        tooltip_window.wm_geometry(f"+{x}+{y}")
        
        label = tk.Label(tooltip_window, text=text, justify=tk.LEFT,
                         background="#ffffe0", relief=tk.SOLID, borderwidth=1,
                         font=("Arial", "9", "normal"), padx=5, pady=2)
        label.pack(ipadx=1)
    
    def hide_tooltip():
        global tooltip_window
        if tooltip_window:
            tooltip_window.destroy()
            tooltip_window = None
    
    # 添加文本处理器，用于将日志输出到文本框
    class TextHandler(logging.Handler):
        def __init__(self, text_widget):
            logging.Handler.__init__(self)
            self.text_widget = text_widget
            
        def emit(self, record):
            msg = self.format(record)
            
            def append():
                self.text_widget.config(state=tk.NORMAL)
                self.text_widget.insert(tk.END, msg + '\n')
                self.text_widget.see(tk.END)  # 自动滚动到最后
                self.text_widget.config(state=tk.DISABLED)
                
            # 在主线程中更新UI
            root.after(0, append)
    
    # 启动主事件循环
    root.mainloop()


# 程序入口点
if __name__ == "__main__":
    try:
        # 直接进入主界面，移除欢迎界面
        main()
    except Exception as e:
        # 捕获并记录未处理的异常
        logging.critical(f"发生未捕获的异常: {e}", exc_info=True)
        try:
            messagebox.showerror("严重错误", f"程序发生错误:\n{e}\n\n请查看日志获取更多信息。")
        except:
            print(f"严重错误: {e}")
        sys.exit(1) 