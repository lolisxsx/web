# Код по схеме model.proto. Создан без protoc: из того же описания собран
# дескриптор средствами библиотеки protobuf. Перегенерация штатным компилятором:
#   protoc --python_out=. model.proto
from google.protobuf import descriptor_pool as _descriptor_pool
from google.protobuf.internal import builder as _builder

DESCRIPTOR = _descriptor_pool.Default().AddSerializedFile(b'\n\x0bmodel.proto\x12\x04chat"J\n\x04User\x12\x0e\n\x02id\x18\x01 \x01(\rR\x02id\x12\x12\n\x04name\x18\x02 \x01(\tR\x04name\x12\x1e\n\x04role\x18\x03 \x01(\x0e2\n.chat.RoleR\x04role"~\n\x07Message\x12\x0e\n\x02id\x18\x01 \x01(\x04R\x02id\x12"\n\x06author\x18\x02 \x01(\x0b2\n.chat.UserR\x06author\x12\x12\n\x04text\x18\x03 \x01(\tR\x04text\x12\x17\n\x07sent_at\x18\x04 \x01(\x03R\x06sentAt\x12\x12\n\x04tags\x18\x05 \x03(\tR\x04tags"4\n\x07History\x12)\n\x08messages\x18\x01 \x03(\x0b2\r.chat.MessageR\x08messages*;\n\x04Role\x12\x14\n\x10ROLE_UNSPECIFIED\x10\x00\x12\r\n\tROLE_USER\x10\x01\x12\x0e\n\nROLE_ADMIN\x10\x02b\x06proto3')
_builder.BuildMessageAndEnumDescriptors(DESCRIPTOR, globals())
_builder.BuildTopDescriptorsAndMessages(DESCRIPTOR, "model_pb2", globals())
