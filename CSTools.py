from io import TextIOWrapper
import shutil
import os
import sys

from PyQt6.QtCore import QRunnable, QThreadPool, Qt, pyqtSlot
from PyQt6.QtWidgets import QApplication, QCheckBox, QGridLayout, QLabel, QMainWindow, QPushButton, QWidget, QScrollArea, QTextBrowser, QLineEdit
from subprocess import run, CalledProcessError, Popen
from typing import Callable

## Welcome to the tools window.
##
## This creates a tool window that can assist in publishing and cleaning of the project.
## The main dependancy of this is PyQt6, which requires QT to be installed.
## Note: You may find semicolons randomly through this file. 
## That is because muscle memory sometimes takes over when switching langauges

# Default flag states
start_publish_for_windows_checked = True
start_publish_for_mac_checked = True
start_publish_for_linux_checked = True
start_single_file_checked = False
start_trimmed_checked = False
start_debug_checked = False
start_compressed_checked = False
start_ahead_of_time_checked = False
start_export_separate_checked = False

# Tool config options
use_on_screen_console = True
use_default_output_console = True
use_exports_text_box = True

default_exports_directory : str = 'Exports'
supported_publish_types : list[str] = ['Exe']

class ToolsWindow(QMainWindow):
	def __init__(self : ToolsWindow) -> None:
		super().__init__()
		self.setWindowTitle('%s Tools' % self.getTitle())

		self.setMinimumWidth(640)
		self.setMinimumHeight(360)
		self.resize(1280, 720)

		global tools_output

		main_layout : QGridLayout = QGridLayout()
		if use_exports_text_box:
			self.export_textbox : QLineEdit = QLineEdit()
			self.export_textbox.setText(default_exports_directory)
			self.export_textbox.setAlignment(Qt.AlignmentFlag.AlignHCenter)
			main_layout.addWidget(self.export_textbox, 0, 0, 1, 2)
		main_layout.addWidget(self.getCleanArea(), 1, 0)
		main_layout.addWidget(self.getPublishArea(), 1, 1)
		if use_on_screen_console:
			main_layout.addWidget(tools_output, 2, 0, 1, 2)
		main_layout.setRowStretch(main_layout.rowCount() - 1, 1)

		main_widget : QWidget = QWidget()
		main_widget.setLayout(main_layout)
		self.setCentralWidget(main_widget)

	# These local methods are defined in order that they appear in the __init__

	def getTitle(self : ToolsWindow) -> str: return os.path.basename(os.getcwd())

	def getCleanArea(self : ToolsWindow) -> QScrollArea:
		clean_area : QScrollArea = QScrollArea()

		clean_items : QGridLayout = QGridLayout()

		clean_title_label : QLabel = QLabel()
		clean_title_label.setText('Clean Tools')
		clean_title_label.setAlignment(Qt.AlignmentFlag.AlignHCenter)

		clean_csharp_button : QPushButton = QPushButton()
		clean_csharp_button.setText('Clean C# Projects')
		clean_csharp_button.clicked.connect(self.cleanCSharpProjects)

		self.flag_dotnet_restore : QCheckBox = QCheckBox()
		self.flag_dotnet_restore.setText('Run Restore')
		self.flag_dotnet_restore.setChecked(True)

		clean_exports_button : QPushButton = QPushButton()
		clean_exports_button.setText('Clean Exports Directory')
		clean_exports_button.clicked.connect(self.cleanExports)

		self.flag_create_exports_folder : QCheckBox = QCheckBox()
		self.flag_create_exports_folder.setText('Remake Exports Folder')

		clean_items.addWidget(clean_title_label, 0, 0, 1, 3)
		clean_items.addWidget(clean_csharp_button, 1, 0, 1, 3)
		clean_items.addWidget(self.flag_dotnet_restore, 2, 1)
		clean_items.addWidget(clean_exports_button, 3, 0, 1, 3)
		clean_items.addWidget(self.flag_create_exports_folder, 4, 1)
		clean_items.setRowStretch(clean_items.rowCount(), 1)

		clean_area.setLayout(clean_items)
		return clean_area

	def cleanCSharpProjects(self : ToolsWindow) -> None:
		log('Cleaning C# Projects ...')
		clean_paths : list[str] = self.discoverProjects('.')

		log('Cleaning all paths: %s' % clean_paths)

		for cln in clean_paths:
			bin_dir : str = '%s/bin' % cln
			obj_dir : str = '%s/obj' % cln

			if os.path.exists(bin_dir):
				log('Deleting %s' % bin_dir)
				shutil.rmtree(bin_dir)
			if os.path.exists(obj_dir):
				log('Deleting %s' % obj_dir)
				shutil.rmtree(obj_dir)

		if self.flag_dotnet_restore.isChecked():
			log('Restoring Projects ...')
			Popen(['dotnet', 'restore'])

	def discoverProjects(self : ToolsWindow, base_dir : str = '.', full_path : bool = False) -> list[str]:
		all_items : list[str] = os.listdir(base_dir)
		all_items.append(base_dir)

		project_paths : list[str] = []

		# Top level project
		if os.path.exists('%s.csproj' % self.getTitle()):
			log('Discovered project: %s.csproj' % self.getTitle())
			if full_path:
				project_paths.append('%s/%s.csproj' % (base_dir, self.getTitle()))
			else:
				project_paths.append(base_dir)

		# Sub Projects
		for itm in all_items:
			csproj_style : str = '%s/%s.csproj' % (itm, itm)
			if os.path.exists(csproj_style):
				log('Discovered project: %s' % csproj_style)
				if full_path:
					project_paths.append(csproj_style)
				else:
					project_paths.append(itm)
		
		return project_paths

	def cleanExports(self : ToolsWindow) -> None:
		log('Trying to Remove \'Exports\'')
		if os.path.exists('Exports'): shutil.rmtree('Exports')
		log('Trying to Remove \'exports\'')
		if os.path.exists('exports'): shutil.rmtree('exports')
		log('Trying to Remove \'Export\'')
		if os.path.exists('Export'): shutil.rmtree('Export')
		log('Trying to Remove \'export\'')
		if os.path.exists('export'): shutil.rmtree('export')

		if self.flag_create_exports_folder.isChecked():
			log('Creating new Exports Directory \'%s\'' % default_exports_directory)
			os.mkdir(default_exports_directory)

	
	def getPublishArea(self : ToolsWindow) -> QScrollArea:
		publish_area : QScrollArea = QScrollArea()
		
		publish_items : QGridLayout = QGridLayout()
		self.publish_thread_pool : QThreadPool = QThreadPool()

		publish_title_label : QLabel = QLabel()
		publish_title_label.setText('Publish Tools')
		publish_title_label.setAlignment(Qt.AlignmentFlag.AlignHCenter)

		def runPublishProjects() -> None:
			self.publish_thread_pool.start(Worker(self.publishProject))

		publish_button : QPushButton = QPushButton()
		publish_button.setText('Publish Projects')
		publish_button.clicked.connect(runPublishProjects)

		self.flag_publish_windows : QCheckBox = QCheckBox()
		self.flag_publish_windows.setText('Publish for Windows')
		self.flag_publish_windows.setChecked(start_publish_for_windows_checked)

		self.flag_publish_mac : QCheckBox = QCheckBox()
		self.flag_publish_mac.setText('Publish for Mac')
		self.flag_publish_mac.setChecked(start_publish_for_mac_checked)
		
		self.flag_publish_linux : QCheckBox = QCheckBox()
		self.flag_publish_linux.setText('Publish for Linux')
		self.flag_publish_linux.setChecked(start_publish_for_linux_checked)

		publish_flag_label : QLabel = QLabel()
		publish_flag_label.setText('Publish Flags')
		publish_flag_label.setAlignment(Qt.AlignmentFlag.AlignHCenter)

		self.flag_publish_single : QCheckBox = QCheckBox()
		self.flag_publish_single.setText('Publish Single File')
		self.flag_publish_single.setChecked(start_single_file_checked)
		
		self.flag_publish_trimmed : QCheckBox = QCheckBox()
		self.flag_publish_trimmed.setText('Publish Trimmed Output')
		self.flag_publish_trimmed.setChecked(start_trimmed_checked)
		
		self.flag_publish_debug : QCheckBox = QCheckBox()
		self.flag_publish_debug.setText('Publish in Debug')
		self.flag_publish_debug.setChecked(start_debug_checked)
		
		self.flag_publish_compress : QCheckBox = QCheckBox()
		self.flag_publish_compress.setText('Publish Compressed')
		self.flag_publish_compress.setChecked(start_compressed_checked)
		
		self.flag_publish_ahead : QCheckBox = QCheckBox()
		self.flag_publish_ahead.setText('Publish Ahead of Time')
		self.flag_publish_ahead.setChecked(start_ahead_of_time_checked)
		
		self.flag_separate_folders : QCheckBox = QCheckBox()
		self.flag_separate_folders.setText('Publish into Separate Folders')
		self.flag_separate_folders.setChecked(start_export_separate_checked)

		publish_items.addWidget(publish_title_label, 0, 0, 1, 3)
		publish_items.addWidget(publish_button, 1, 0, 1, 3)
		publish_items.addWidget(self.flag_publish_windows, 2, 0)
		publish_items.addWidget(self.flag_publish_mac, 2, 1)
		publish_items.addWidget(self.flag_publish_linux, 2, 2)
		publish_items.addWidget(publish_flag_label, 3, 0, 1, 3)
		publish_items.addWidget(self.flag_publish_single, 4, 0)
		publish_items.addWidget(self.flag_publish_trimmed, 4, 1)
		publish_items.addWidget(self.flag_publish_debug, 4, 2)
		publish_items.addWidget(self.flag_publish_compress, 5, 0)
		publish_items.addWidget(self.flag_publish_ahead, 5, 1)
		publish_items.addWidget(self.flag_separate_folders, 5, 2)
		publish_items.setRowStretch(publish_items.rowCount(), 1)

		publish_area.setLayout(publish_items)

		return publish_area

	def publishProject(self : ToolsWindow) -> None:
		log('Publishing C# Projects ... ')
		project_paths : list[str] = self.discoverProjects('.', True)
		publish_files : list[str] = []
		
		for csproj_file in project_paths:
			csproj_file_read : TextIOWrapper = open(csproj_file, 'r')
			csproj_str : str = csproj_file_read.read()
			for tpe in supported_publish_types:
				if csproj_str.__contains__('<OutputType>%s</OutputType>' % tpe):
					publish_files.append(csproj_file)
					log('Discovered Publishing Project: %s' % csproj_file)

		publish_profiles : list[str] = []
		publish_platforms : list[str] = []

		if self.flag_publish_windows.isChecked():
			log('Adding publishing to Windows')
			publish_profiles.append('Windows')
			publish_platforms.append('win32')

		if self.flag_publish_mac.isChecked():
			log('Adding publishing to MacOS')
			publish_profiles.append('MacOS')
			publish_platforms.append('darwin')
		
		if self.flag_publish_linux.isChecked():
			log('Adding publishing to Linux')
			publish_profiles.append('Linux')
			publish_platforms.append('linux')

		base_out : str = default_exports_directory

		if use_exports_text_box:
			base_out = self.export_textbox.text()
		
		for csproj_file in publish_files:
			for profile in publish_profiles:
				pubprof : str = '-p:PublishProfile=%s' % profile
				relstr = "Debug" if self.flag_publish_debug.isChecked() else "Release"
				pub_aot : bool = self.flag_publish_ahead.isChecked()

				# Currently this only checks for items like win*, darwin*, linux*. For this, it does not allow aix or freebsd native AOT.
				if pub_aot and not sys.platform.startswith(publish_platforms[publish_profiles.index(profile)]):
					pub_aot = False
					log('Cannot publish ahead of time for another platform. See https://learn.microsoft.com/en-us/dotnet/core/deploying/native-aot/?tabs=windows%2Cnet8#limitations-of-native-aot-deployment')
				elif pub_aot:
					log('Publishing ahead of time using %s' % profile)
				log('Publishing using %s' % profile)

				adj_out : str = base_out

				if self.flag_separate_folders.isChecked():
					adj_out = base_out + '/%s' % publish_platforms[publish_profiles.index(profile)]

				self.publish_error_output : str = ''
				try:
					sp = Popen(
						[
							"dotnet",
							"publish",
							csproj_file,
							"-c",
							relstr,
							"--self-contained",
							"%s" % self.flag_publish_single.isChecked(),
							pubprof,
							"-p",
							"PublishSingleFile=%s" % self.flag_publish_single.isChecked(),
							"-p",
							"PublishTrimmed=%s" % self.flag_publish_trimmed.isChecked(),
							"-p",
							"EnableCompressionInSingleFile=%s" % self.flag_publish_compress.isChecked(),
							"-p",
							"PublishAot=%s" % pub_aot,
							"-o",
							adj_out
						],
						text=True
					)
					ret_code = sp.wait()
					if ret_code != 0:
						self.publish_error_output = sp.stderr.decode()
						raise CalledProcessError(self.publish_error_output)
				except:
					log('An error occured while publishing with: %s\n\t%s' % (pubprof, self.publish_error_output))
				else:
					log('Publishing Using %s Completed' % profile)
		log('Running Publish Completed')


class Worker(QRunnable):
	def __init__(self, method : Callable[..., None]) -> None:
		super().__init__()
		self.runner = method

	@pyqtSlot()
	def run(self) -> None:
		self.runner()

# This is where the application is made and ran.
if __name__ == '__main__':
	app : QApplication = QApplication(sys.argv)

	# custom print output on screen without override the default output
	tools_output : QTextBrowser = QTextBrowser()

	def log(message : str) -> None:
		if use_on_screen_console:
			tools_output.append(message)
		if use_default_output_console:
			print(message)

	window : ToolsWindow = ToolsWindow()
	window.show()

	app.exec()

