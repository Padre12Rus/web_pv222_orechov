import 'dart:convert';
import 'package:http/http.dart' as http;
import 'storage_service.dart';

class ApiService {
  static const String baseUrl = 'http://localhost:8000/api';
  
  final http.Client _client;
  final StorageService _storageService;
  
  ApiService({
    http.Client? client,
    StorageService? storageService,
  })  : _client = client ?? http.Client(),
        _storageService = storageService ?? StorageService();
  
  
  Future<Map<String, dynamic>> login({
    required String emailOrPhone,
    required String password,
  }) async {
    final url = Uri.parse('$baseUrl/auth/login');
    
    final response = await _client.post(
      url,
      headers: {'Content-Type': 'application/json'},
      body: jsonEncode({
        'email_or_phone': emailOrPhone,
        'password': password,
      }),
    );
    
    _handleError(response);
    
    final data = jsonDecode(response.body) as Map<String, dynamic>;
    
    if (data['token'] != null) {
      await _storageService.saveToken(data['token'] as String);
    }
    
    return data;
  }
  
  Future<Map<String, dynamic>> register({
    required String name,
    required String phone,
    required String password,
  }) async {
    final url = Uri.parse('$baseUrl/auth/register');
    
    final response = await _client.post(
      url,
      headers: {'Content-Type': 'application/json'},
      body: jsonEncode({
        'name': name,
        'phone': phone,
        'password': password,
      }),
    );
    
    _handleError(response);
    
    final data = jsonDecode(response.body) as Map<String, dynamic>;
    
    if (data['token'] != null) {
      await _storageService.saveToken(data['token'] as String);
    }
    
    return data;
  }
  
  Future<void> logout() async {
    final url = Uri.parse('$baseUrl/auth/logout');
    final token = await _storageService.getToken();
    
    final response = await _client.post(
      url,
      headers: _getAuthHeaders(token),
    );
    
    _handleError(response);
    
    await _storageService.removeToken();
  }
  
  
  Future<Map<String, dynamic>> getCurrentUser() async {
    final url = Uri.parse('$baseUrl/user/me');
    final token = await _storageService.getToken();
    
    final response = await _client.get(
      url,
      headers: _getAuthHeaders(token),
    );
    
    _handleError(response);
    
    return jsonDecode(response.body) as Map<String, dynamic>;
  }
  
  
  Future<List<Map<String, dynamic>>> getChats() async {
    final url = Uri.parse('$baseUrl/chats');
    final token = await _storageService.getToken();
    
    final response = await _client.get(
      url,
      headers: _getAuthHeaders(token),
    );
    
    _handleError(response);
    
    final data = jsonDecode(response.body) as List<dynamic>;
    return data.cast<Map<String, dynamic>>();
  }
  
  Future<List<Map<String, dynamic>>> searchChats(String query) async {
    final url = Uri.parse('$baseUrl/chats/search').replace(queryParameters: {'q': query});
    final token = await _storageService.getToken();
    
    final response = await _client.get(
      url,
      headers: _getAuthHeaders(token),
    );
    
    _handleError(response);
    
    final data = jsonDecode(response.body) as List<dynamic>;
    return data.cast<Map<String, dynamic>>();
  }
  
  
  Future<List<Map<String, dynamic>>> getContacts() async {
    final url = Uri.parse('$baseUrl/contacts');
    final token = await _storageService.getToken();
    
    final response = await _client.get(
      url,
      headers: _getAuthHeaders(token),
    );
    
    _handleError(response);
    
    final data = jsonDecode(response.body) as List<dynamic>;
    return data.cast<Map<String, dynamic>>();
  }
  
  Future<Map<String, dynamic>> createChat(int userId) async {
    final url = Uri.parse('$baseUrl/chats/create');
    final token = await _storageService.getToken();
    
    final response = await _client.post(
      url,
      headers: _getAuthHeaders(token),
      body: jsonEncode({'user_id': userId}),
    );
    
    _handleError(response);
    
    return jsonDecode(response.body) as Map<String, dynamic>;
  }
  
  
  Future<List<Map<String, dynamic>>> getMessages(int chatId) async {
    final url = Uri.parse('$baseUrl/chats/$chatId/messages');
    final token = await _storageService.getToken();
    
    final response = await _client.get(
      url,
      headers: _getAuthHeaders(token),
    );
    
    _handleError(response);
    
    final data = jsonDecode(response.body) as List<dynamic>;
    return data.cast<Map<String, dynamic>>();
  }
  
  Future<Map<String, dynamic>> sendMessage({
    required int chatId,
    required String text,
  }) async {
    final url = Uri.parse('$baseUrl/chats/$chatId/messages');
    final token = await _storageService.getToken();
    
    final response = await _client.post(
      url,
      headers: _getAuthHeaders(token),
      body: jsonEncode({'text': text}),
    );
    
    _handleError(response);
    
    return jsonDecode(response.body) as Map<String, dynamic>;
  }
  
  
  Map<String, String> _getAuthHeaders(String? token) {
    final headers = <String, String>{
      'Content-Type': 'application/json',
    };
    
    if (token != null) {
      headers['Authorization'] = 'Bearer $token';
    }
    
    return headers;
  }
  
  void _handleError(http.Response response) {
    if (response.statusCode >= 400) {
      try {
        final errorData = jsonDecode(response.body) as Map<String, dynamic>;
        final errorMessage = errorData['error'] as String? ?? 'Ошибка сервера';
        throw Exception(errorMessage);
      } catch (e) {
        if (e is Exception) rethrow;
        throw Exception('Ошибка ${response.statusCode}: ${response.body}');
      }
    }
  }
  
  void dispose() {
    _client.close();
  }
}
