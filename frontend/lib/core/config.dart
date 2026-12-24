// 接続先URL。ビルド時に --dart-define=API_BASE_URL=... で渡す(ハードコードしない)
const String apiBaseUrl = String.fromEnvironment('API_BASE_URL');

// APIのパス接頭辞(2system-design.md の API設計)
const String apiPathPrefix = '/api/v1';

// 一覧取得の1回あたりの上限(APIの上限と同じ値。表示側では参考値として使う)
const int pageLimitMax = 20;

// 通信タイムアウト秒数
const int connectTimeoutSeconds = 10;
const int receiveTimeoutSeconds = 30;

// HTTPヘッダー名と認証方式
const String authorizationHeader = 'Authorization';
const String bearerPrefix = 'Bearer ';

// リフレッシュAPIのパス
const String refreshPath = '/auth/refresh';

// セキュアストレージのキー
const String accessTokenStorageKey = 'access_token';
const String refreshTokenStorageKey = 'refresh_token';

// GoogleのサーバークライアントID(IDトークンの発行に必要。秘密ではないが --dart-define で渡す)
const String googleServerClientId =
    String.fromEnvironment('GOOGLE_SERVER_CLIENT_ID');
const List<String> googleSignInScopes = ['email'];

// 認証APIのパス
const String googleLoginPath = '/auth/google';
const String logoutPath = '/auth/logout';

// ルートのパス
const String homeRoute = '/';
const String loginRoute = '/login';
const String splashRoute = '/splash';

// 削除ボタンを表示する時間(表示のためだけに使う。拒否の判断はAPIが行う)
const int deletableHours = 24;

// 画面のパス
const String settingsRoute = '/settings';
const String newPostRoute = '/posts/new';
const String parentQueryKey = 'parent';
