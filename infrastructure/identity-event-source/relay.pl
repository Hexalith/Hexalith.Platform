# Fixed loopback publications to the two private component ports only.
use strict;
use warnings;
use IO::Socket::INET;
use IO::Select;
$SIG{CHLD} = 'IGNORE';
my %target = (5432 => 'db', 8080 => 'kc');
my $listeners = IO::Select->new();
for my $port (keys %target) {
    $listeners->add(IO::Socket::INET->new(LocalPort => $port, Listen => 32, ReuseAddr => 1) or die);
}
while (1) {
    for my $listener ($listeners->can_read) {
        my $client = $listener->accept or next;
        my $child = fork;
        next unless defined $child && $child == 0;
        my $port = $listener->sockport;
        my $server = IO::Socket::INET->new(PeerHost => $target{$port}, PeerPort => $port, Timeout => 3) or exit;
        my $pair = IO::Select->new($client, $server);
        while (my @ready = $pair->can_read(180)) {
            for my $in (@ready) {
                my $out = $in == $client ? $server : $client;
                sysread($in, my $buffer, 16384) or exit;
                while (length $buffer) {
                    my $sent = syswrite($out, $buffer) or exit;
                    substr($buffer, 0, $sent, '');
                }
            }
        }
        exit;
    }
}
