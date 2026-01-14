class Message {
  final int id;
  final String text;
  final int senderId;
  final DateTime createdAt;
  
  Message({
    required this.id,
    required this.text,
    required this.senderId,
    required this.createdAt,
  });
  
  factory Message.fromJson(Map<String, dynamic> json) {
    return Message(
      id: json['id'] as int,
      text: json['text'] as String,
      senderId: json['sender_id'] as int,
      createdAt: DateTime.parse(json['created_at'] as String),
    );
  }
  
  Map<String, dynamic> toJson() {
    return {
      'id': id,
      'text': text,
      'sender_id': senderId,
      'created_at': createdAt.toIso8601String(),
    };
  }
  
  String getFormattedTime() {
    final hour = createdAt.hour.toString().padLeft(2, '0');
    final minute = createdAt.minute.toString().padLeft(2, '0');
    return '$hour:$minute';
  }
}
