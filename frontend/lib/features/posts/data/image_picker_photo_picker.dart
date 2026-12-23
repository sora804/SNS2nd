import 'package:image_picker/image_picker.dart';

import '../../../core/error/app_error.dart';
import '../domain/post_repository.dart';

const String _pickFailedMessage = 'Photo selection failed';

// image_picker で端末のギャラリーから写真を選ぶ実装
class ImagePickerPhotoPicker implements PhotoPicker {
  ImagePickerPhotoPicker(this._picker);

  final ImagePicker _picker;

  // ギャラリーを開いて選んだ写真のパスを返す
  // @return Future<String?>: パス。取り消しは null。失敗時は AppError
  @override
  Future<String?> pickPhotoPath() async {
    try {
      final file = await _picker.pickImage(source: ImageSource.gallery);
      return file?.path;
    } on Exception {
      throw const AppError(AppErrorKind.unknown, _pickFailedMessage);
    }
  }
}
