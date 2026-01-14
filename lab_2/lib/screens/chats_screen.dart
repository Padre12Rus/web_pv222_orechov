import 'package:flutter/material.dart';
import '../services/api_service.dart';
import '../models/chat.dart';
import '../models/user.dart';
import '../utils/colors.dart';
import 'contacts_screen.dart';
import 'message_screen.dart';

class ChatsScreen extends StatefulWidget {
  const ChatsScreen({super.key});

  @override
  State<ChatsScreen> createState() => _ChatsScreenState();
}

class _ChatsScreenState extends State<ChatsScreen> {
  final _apiService = ApiService();
  final _searchController = TextEditingController();
  List<Chat> _chats = [];
  User? _currentUser;
  bool _isLoading = true;
  String _selectedNavItem = 'Чаты';

  @override
  void initState() {
    super.initState();
    _loadData();
  }

  @override
  void dispose() {
    _searchController.dispose();
    _apiService.dispose();
    super.dispose();
  }

  Future<void> _loadData() async {
    setState(() {
      _isLoading = true;
    });

    try {
      final userData = await _apiService.getCurrentUser();
      _currentUser = User.fromJson(userData);
      
      final chatsData = await _apiService.getChats();
      _chats = chatsData.map((json) => Chat.fromJson(json)).toList();
    } catch (e) {
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(content: Text('Ошибка загрузки данных: $e')),
        );
      }
    } finally {
      if (mounted) {
        setState(() {
          _isLoading = false;
        });
      }
    }
  }

  Future<void> _handleSearch(String query) async {
    if (query.isEmpty) {
      _loadData();
      return;
    }

    try {
      final chatsData = await _apiService.searchChats(query);
      if (mounted) {
        setState(() {
          _chats = chatsData.map((json) => Chat.fromJson(json)).toList();
        });
      }
    } catch (e) {
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(content: Text('Ошибка поиска: $e')),
        );
      }
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: AppColors.background,
      body: Row(
        children: [
          Container(
            width: 320,
            decoration: const BoxDecoration(
              color: AppColors.background,
              border: Border(
                right: BorderSide(color: AppColors.border, width: 1),
              ),
            ),
            child: Column(
              children: [
                Padding(
                  padding: const EdgeInsets.all(16.0),
                  child: Row(
                    children: [
                      CircleAvatar(
                        radius: 32,
                        backgroundImage: _currentUser?.avatarUrl != null
                            ? AssetImage(_currentUser!.avatarUrl!)
                            : null,
                        child: _currentUser?.avatarUrl == null
                            ? const Icon(Icons.person, size: 32)
                            : null,
                      ),
                      const SizedBox(width: 12),
                      Expanded(
                        child: Text(
                          _currentUser?.name ?? 'Загрузка...',
                          style: const TextStyle(
                            fontSize: 16,
                            fontWeight: FontWeight.w500,
                            color: AppColors.foreground,
                          ),
                          overflow: TextOverflow.ellipsis,
                        ),
                      ),
                    ],
                  ),
                ),
                const SizedBox(height: 8),
                
                Padding(
                  padding: const EdgeInsets.symmetric(horizontal: 16.0),
                  child: Column(
                    children: [
                      _buildNavItem('Чаты', Icons.chat_bubble_outline),
                      const SizedBox(height: 8),
                      _buildNavItem('Контакты', Icons.contacts_outlined),
                      const SizedBox(height: 8),
                      _buildNavItem('Настройки', Icons.settings_outlined),
                    ],
                  ),
                ),
              ],
            ),
          ),
          
          Expanded(
            child: Column(
              children: [
                Container(
                  padding: const EdgeInsets.all(16.0),
                  decoration: const BoxDecoration(
                    color: AppColors.accentTransparent,
                    border: Border(
                      bottom: BorderSide(color: AppColors.border, width: 1),
                    ),
                  ),
                  child: TextField(
                    controller: _searchController,
                    onChanged: _handleSearch,
                    decoration: InputDecoration(
                      hintText: 'Поиск',
                      prefixIcon: const Icon(Icons.search, color: AppColors.muted),
                      filled: true,
                      fillColor: AppColors.background,
                      border: OutlineInputBorder(
                        borderRadius: BorderRadius.circular(12),
                        borderSide: BorderSide.none,
                      ),
                      focusedBorder: OutlineInputBorder(
                        borderRadius: BorderRadius.circular(12),
                        borderSide: const BorderSide(
                          color: AppColors.primary,
                          width: 2,
                        ),
                      ),
                      contentPadding: const EdgeInsets.symmetric(
                        horizontal: 16,
                        vertical: 16,
                      ),
                    ),
                  ),
                ),
                
                Expanded(
                  child: _isLoading
                      ? const Center(child: CircularProgressIndicator())
                      : _chats.isEmpty
                          ? const Center(
                              child: Text(
                                'Нет чатов',
                                style: TextStyle(
                                  color: AppColors.muted,
                                  fontSize: 16,
                                ),
                              ),
                            )
                          : ListView.separated(
                              itemCount: _chats.length,
                              separatorBuilder: (context, index) => const Divider(
                                height: 1,
                                color: AppColors.border,
                              ),
                              itemBuilder: (context, index) {
                                final chat = _chats[index];
                                return _buildChatItem(chat);
                              },
                            ),
                ),
              ],
            ),
          ),
        ],
      ),
    );
  }

  Widget _buildNavItem(String title, IconData icon) {
    final isActive = _selectedNavItem == title;
    return InkWell(
      onTap: () {
        if (title == 'Контакты') {
          Navigator.of(context).push(
            MaterialPageRoute(
              builder: (context) => const ContactsScreen(),
            ),
          );
        } else {
          setState(() {
            _selectedNavItem = title;
          });
        }
      },
      borderRadius: BorderRadius.circular(8),
      child: Container(
        padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 12),
        decoration: BoxDecoration(
          color: isActive ? AppColors.accent : Colors.transparent,
          borderRadius: BorderRadius.circular(8),
        ),
        child: Row(
          children: [
            Icon(
              icon,
              size: 20,
              color: isActive ? AppColors.primary : AppColors.muted,
            ),
            const SizedBox(width: 12),
            Text(
              title,
              style: TextStyle(
                fontSize: 14,
                fontWeight: FontWeight.w500,
                color: isActive ? AppColors.foreground : AppColors.muted,
              ),
            ),
          ],
        ),
      ),
    );
  }

  Widget _buildChatItem(Chat chat) {
    return InkWell(
      onTap: () {
        if (_currentUser != null) {
          Navigator.of(context).push(
            MaterialPageRoute(
              builder: (context) => MessageScreen(
                chat: chat,
                currentUserId: _currentUser!.id,
              ),
            ),
          ).then((_) {
            _loadData();
          });
        }
      },
      child: Container(
        padding: const EdgeInsets.all(16.0),
        color: Colors.transparent,
        child: Row(
          children: [
            CircleAvatar(
              radius: 28,
              backgroundImage: chat.avatarUrl != null
                  ? AssetImage(chat.avatarUrl!)
                  : null,
              child: chat.avatarUrl == null
                  ? const Icon(Icons.person, size: 28)
                  : null,
            ),
            const SizedBox(width: 16),
            
            Expanded(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Row(
                    mainAxisAlignment: MainAxisAlignment.spaceBetween,
                    children: [
                      Expanded(
                        child: Text(
                          chat.name,
                          style: const TextStyle(
                            fontSize: 16,
                            fontWeight: FontWeight.w500,
                            color: AppColors.foreground,
                          ),
                          overflow: TextOverflow.ellipsis,
                        ),
                      ),
                      Text(
                        chat.getFormattedTime(),
                        style: const TextStyle(
                          fontSize: 12,
                          color: AppColors.muted,
                        ),
                      ),
                    ],
                  ),
                  const SizedBox(height: 4),
                  Text(
                    chat.lastMessage ?? '',
                    style: const TextStyle(
                      fontSize: 14,
                      color: AppColors.muted,
                    ),
                    overflow: TextOverflow.ellipsis,
                    maxLines: 1,
                  ),
                ],
              ),
            ),
          ],
        ),
      ),
    );
  }
}

