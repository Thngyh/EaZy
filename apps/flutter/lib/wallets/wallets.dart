import 'dart:math';

import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:file_saver/file_saver.dart';
import 'package:pdf/pdf.dart';
import 'package:pdf/widgets.dart' as pw;

import '../core/api_client.dart';
import '../auth/identity_gateway.dart';
import '../design/states.dart';
import '../design/components.dart';

typedef WalletData = Map<String, Object?>;
const receiptFields = <String, String>{
  'Transaction reference': 'transaction_id',
  'Receipt reference': 'receipt_id',
  'Type': 'transaction_type',
  'Status': 'status',
  'Posted at': 'posted_at',
  'Reason': 'reason',
};
String accountLabel(Object? type) => switch (type) {
  'personal' => 'Personal Wallet',
  'home' => 'Home Wallet',
  'mock_clearing' => 'Simulated funding',
  'mock_adjustment' => 'Owner simulation adjustment',
  'electricity_bill' => 'Electricity bills',
  _ => 'Unavailable',
};

String money(int sen) =>
    'RM${sen < 0 ? '-' : ''}${sen.abs() ~/ 100}.${(sen.abs() % 100).toString().padLeft(2, '0')}';
String transactionTitle(WalletData row) => switch (row['transaction_type']) {
  'transfer' =>
    'Transfer ${row['property_name'] is String ? 'to ${row['property_name']}' : 'to Home Wallet'}',
  'topup' => 'Top up',
  'electricity_charge' => 'Electricity usage',
  'settlement' => 'Bill payment',
  'refund' => 'Refund',
  'adjustment' => 'Balance adjustment',
  'bill_payment' => 'Bill payment',
  _ => 'Wallet transaction',
};

String signedMoney(int sen) => '${sen < 0 ? '-' : '+'}${money(sen.abs())}';

String transactionSubtitle(WalletData row) => switch (row['transaction_type']) {
  'transfer' => 'Personal Wallet to Home Wallet',
  'topup' => 'Wallet top up',
  'electricity_charge' => 'Home Wallet electricity charge',
  'settlement' || 'bill_payment' => 'Electricity bill payment',
  'refund' => 'Wallet credit refund',
  _ => 'Wallet transaction',
};
String walletError(Object? error) {
  if (error is! ApiFailure) {
    return 'Transaction failed. Try again.';
  }
  return switch (error.code) {
    'INSUFFICIENT_FUNDS' => 'Insufficient funds. Check your available balance.',
    'RECENT_AUTH_REQUIRED' => 'Re-authenticate before making an adjustment.',
    'IDEMPOTENCY_CONFLICT' =>
      'This request key has different details. Review your previous request.',
    'SIMULATION_DISABLED' => 'Wallet simulation is disabled.',
    'INELIGIBLE_WALLET' ||
    'INACTIVE_WALLET' => 'This Home Wallet is not available for funding.',
    'SELF_APPROVAL_FORBIDDEN' =>
      'A separate test administrator must review your request.',
    _ =>
      error.status == 403 || error.status == 404
          ? 'Access revoked or unavailable. Refresh your authorized wallets.'
          : error.message,
  };
}

String newKey() => List.generate(
  24,
  (_) => Random.secure().nextInt(256).toRadixString(16).padLeft(2, '0'),
).join();

class WalletHome extends StatefulWidget {
  const WalletHome({required this.api, required this.profile, super.key});
  final ApiClient api;
  final IdentityProfile profile;
  @override
  State<WalletHome> createState() => _WalletHomeState();
}

class _WalletHomeState extends State<WalletHome> {
  late Future<List<Object>> data;
  @override
  void initState() {
    super.initState();
    refresh();
  }

  void refresh() => setState(() {
    data = observeRequest(load());
  });
  Future<List<Object>> load() async => [
    await widget.api.request('GET', 'wallets/personal'),
    await widget.api.records('wallets/home'),
    await widget.api.records('wallets/topup-requests'),
  ];
  Future<void> open(WalletData wallet, List<WalletData> homes) async {
    await Navigator.of(context).push(
      MaterialPageRoute<void>(
        builder: (_) => WalletDetail(
          api: widget.api,
          profile: widget.profile,
          walletId: wallet['id'] as String,
          homes: homes,
        ),
      ),
    );
    if (mounted) {
      refresh();
    }
  }

  @override
  Widget build(BuildContext context) => Scaffold(
    appBar: AppBar(title: const Text('My wallets')),
    body: FutureBuilder<List<Object>>(
      future: data,
      builder: (context, snapshot) {
        if (snapshot.connectionState != ConnectionState.done) {
          return const LoadingView();
        }
        if (snapshot.hasError) {
          return ErrorView(
            message: walletError(snapshot.error),
            onRetry: refresh,
          );
        }
        final personal = snapshot.data![0] as WalletData;
        final homes = snapshot.data![1] as List<WalletData>;
        final requests = snapshot.data![2] as List<WalletData>;
        return ListView(
          padding: const EdgeInsets.all(16),
          children: [
            ListTile(
              leading: Image.asset(
                'assets/eazy_power_icon.png',
                width: 44,
                semanticLabel: 'EaZy original logo',
              ),
              title: const Text('FYP test credit · MYR'),
              subtitle: const Text('Simulated funds'),
            ),
            Card(
              child: Padding(
                padding: const EdgeInsets.all(12),
                child: ListTile(
                  leading: const Icon(
                    Icons.account_balance_wallet_outlined,
                    size: 32,
                  ),
                  title: const Text('Personal Wallet'),
                  subtitle: Text(money(personal['available_sen'] as int)),
                  trailing: const Icon(Icons.chevron_right),
                  onTap: () => open(personal, homes),
                ),
              ),
            ),
            if (personal['available_sen'] == 0)
              const Padding(
                padding: EdgeInsets.all(12),
                child: Text(
                  'Empty wallet. Request a simulated top-up for verification.',
                ),
              ),
            Text(
              widget.profile.role == 'OWNER'
                  ? 'My Home Wallets'
                  : 'Authorized Home Wallets',
              style: Theme.of(context).textTheme.titleLarge,
            ),
            if (homes.isEmpty)
              const Padding(
                padding: EdgeInsets.all(12),
                child: Text('No eligible prepaid Home Wallets.'),
              ),
            for (final wallet in homes)
              Card(
                child: ListTile(
                  title: const Text('Home Wallet'),
                  subtitle: Text(
                    '${money(wallet['available_sen'] as int)}\nMonitoring Point ${wallet['monitoring_point_id']}',
                  ),
                  isThreeLine: true,
                  onTap: () => open(wallet, homes),
                ),
              ),
            const SizedBox(height: 16),
            Text(
              'My top-up requests',
              style: Theme.of(context).textTheme.titleLarge,
            ),
            if (requests.isEmpty) const Text('No top-up requests yet.'),
            for (final request in requests)
              ListTile(
                title: Text(money(request['amount_sen'] as int)),
                subtitle: Text(
                  '${request['status'] == 'pending' ? 'Pending verification' : request['status']} · ${formatMyt(request['created_at'])}',
                ),
                trailing: request['receipt_id'] == null
                    ? null
                    : TextButton(
                        onPressed: () => Navigator.of(context).push(
                          MaterialPageRoute<void>(
                            builder: (_) => ReceiptPage(
                              api: widget.api,
                              receiptId: request['receipt_id'] as String,
                            ),
                          ),
                        ),
                        child: const Text('Receipt'),
                      ),
              ),
            OutlinedButton(
              onPressed: refresh,
              child: const Text('Refresh wallets'),
            ),
          ],
        );
      },
    ),
  );
}

class WalletDetail extends StatefulWidget {
  const WalletDetail({
    required this.api,
    required this.profile,
    required this.walletId,
    required this.homes,
    super.key,
  });
  final ApiClient api;
  final IdentityProfile profile;
  final String walletId;
  final List<WalletData> homes;
  @override
  State<WalletDetail> createState() => _WalletDetailState();
}

class _WalletDetailState extends State<WalletDetail> {
  late Future<WalletData> wallet;
  @override
  void initState() {
    super.initState();
    refresh();
  }

  void refresh() => setState(() {
    wallet = observeRequest(
      widget.api.request('GET', 'wallets/${widget.walletId}'),
    );
  });
  Future<void> form(String kind) async {
    await Navigator.of(context).push(
      MaterialPageRoute<void>(
        builder: (_) => WalletOperationPage(
          api: widget.api,
          walletId: widget.walletId,
          kind: kind,
          homes: widget.homes,
        ),
      ),
    );
    if (mounted) {
      refresh();
    }
  }

  @override
  Widget build(BuildContext context) => Scaffold(
    appBar: AppBar(title: const Text('Wallet details')),
    body: FutureBuilder<WalletData>(
      future: wallet,
      builder: (context, snapshot) {
        if (snapshot.connectionState != ConnectionState.done) {
          return const LoadingView();
        }
        if (snapshot.hasError) {
          return ErrorView(
            message: walletError(snapshot.error),
            onRetry: refresh,
          );
        }
        final row = snapshot.data!;
        final personal = row['wallet_type'] == 'personal';
        return ListView(
          padding: const EdgeInsets.all(16),
          children: [
            Text(
              personal ? 'Personal Wallet' : 'Home Wallet',
              style: Theme.of(context).textTheme.headlineSmall,
            ),
            Text(
              money(row['available_sen'] as int),
              style: Theme.of(context).textTheme.displaySmall,
            ),
            StatusPill(
              'FYP test credit · ${row['status']}',
              icon: Icons.science_outlined,
            ),
            if (!personal)
              Text('Monitoring Point ${row['monitoring_point_id']}'),
            const SizedBox(height: 16),
            FilledButton(
              onPressed: row['status'] == 'active' ? () => form('topup') : null,
              child: const Text('Request simulated top-up'),
            ),
            if (personal)
              OutlinedButton(
                onPressed: widget.homes.isEmpty ? null : () => form('transfer'),
                child: const Text('Transfer to Home Wallet'),
              ),
            OutlinedButton(
              onPressed: () => Navigator.of(context).push(
                MaterialPageRoute<void>(
                  builder: (_) => WalletHistoryPage(
                    api: widget.api,
                    walletId: widget.walletId,
                  ),
                ),
              ),
              child: const Text('Transaction history'),
            ),
            TextButton(
              onPressed: refresh,
              child: const Text('Refresh balance'),
            ),
          ],
        );
      },
    ),
  );
}

class WalletOperationPage extends StatefulWidget {
  const WalletOperationPage({
    required this.api,
    required this.walletId,
    required this.kind,
    this.homes = const [],
    this.demoCheckout = false,
    this.consumer = false,
    this.availableSen,
    super.key,
  });
  final ApiClient api;
  final String walletId;
  final String kind;
  final List<WalletData> homes;
  final bool demoCheckout;
  final bool consumer;
  final int? availableSen;
  @override
  State<WalletOperationPage> createState() => _WalletOperationPageState();
}

class _WalletOperationPageState extends State<WalletOperationPage> {
  final amount = TextEditingController();
  final reason = TextEditingController();
  final password = TextEditingController();
  String operationKey = newKey();
  String? destination;
  String direction = 'credit';
  String? error;
  WalletData? result;
  bool busy = false;
  bool submitted = false;
  bool terminalFailure = false;

  Future<void> refreshPending() async {
    if (busy || result?['status'] != 'pending') return;
    setState(() {
      busy = true;
      error = null;
    });
    try {
      final requests = await widget.api.records('wallets/topup-requests');
      final matches = requests.where((row) => row['id'] == result!['id']);
      if (mounted && matches.isNotEmpty) {
        setState(() {
          result = matches.single;
          terminalFailure = const {
            'failed',
            'rejected',
          }.contains(result!['status']);
        });
      }
    } on ApiFailure catch (failure) {
      if (mounted) setState(() => error = walletError(failure));
    } finally {
      if (mounted) setState(() => busy = false);
    }
  }

  @override
  void initState() {
    super.initState();
    destination = widget.homes.isEmpty
        ? null
        : widget.homes.first['id'] as String;
  }

  @override
  void dispose() {
    amount.dispose();
    reason.dispose();
    password.dispose();
    super.dispose();
  }

  void startNewTransaction() {
    if (busy || !terminalFailure) {
      return;
    }
    setState(() {
      operationKey = newKey();
      amount.clear();
      reason.clear();
      password.clear();
      destination = widget.homes.isEmpty
          ? null
          : widget.homes.first['id'] as String;
      direction = 'credit';
      error = null;
      result = null;
      submitted = false;
      terminalFailure = false;
    });
  }

  Future<void> submit() async {
    if (busy || terminalFailure || result != null) {
      return;
    }
    if (!RegExp(r'^[0-9]+(?:\.[0-9]{1,2})?$').hasMatch(amount.text) ||
        (widget.kind == 'adjustment' && reason.text.trim().isEmpty)) {
      setState(() {
        error = 'Enter a positive MYR amount with at most two decimals and the required reason.';
      });
      return;
    }
    setState(() {
      busy = true;
      error = null;
      submitted = true;
    });
    try {
      if (widget.kind == 'adjustment') {
        final identity = widget.api.identity;
        if (identity is! RecentIdentityGateway) {
          throw const ApiFailure(
            'Re-authentication is unavailable for this account.',
          );
        }
        await (identity as RecentIdentityGateway).reauthenticate(
          password: password.text,
        );
      }
      final body = <String, Object?>{
        'amount': amount.text,
        'currency': 'MYR',
        'idempotency_key': operationKey,
      };
      final String path;
      if (widget.kind == 'adjustment') {
        path = 'wallets/${widget.walletId}/adjustments';
        body.addAll({'direction': direction, 'reason': reason.text.trim()});
      } else {
        path = widget.kind == 'transfer'
            ? 'wallets/transfers'
            : 'wallets/topup-requests';
        body['destination_wallet_id'] = widget.kind == 'transfer'
            ? destination
            : widget.walletId;
      }
      var response = await widget.api.request('POST', path, body: body);
      if (widget.kind == 'topup' &&
          widget.demoCheckout &&
          response['status'] == 'pending') {
        response = await widget.api.request(
          'POST',
          "wallets/topup-requests/${response['id']}/confirm-demo",
          body: {},
        );
        // Confirmation is not approval. Only the independently authenticated
        // local verifier can post; bounded polling never calls an admin route.
        for (
          var attempt = 0;
          attempt < 15 && response['status'] == 'pending';
          attempt++
        ) {
          await Future<void>.delayed(const Duration(seconds: 2));
          if (!mounted) return;
          final requests = await widget.api.records('wallets/topup-requests');
          final matches = requests.where((row) => row['id'] == response['id']);
          if (matches.isNotEmpty) response = matches.single;
        }
      }
      if (mounted) {
        setState(() {
          result = response;
          terminalFailure = const {
            'failed',
            'rejected',
          }.contains(response['status']);
        });
      }
    } on ApiFailure catch (failure) {
      if (mounted) {
        setState(() {
          error = walletError(failure);
          terminalFailure =
              (failure.status == 409 &&
                  const {
                    'INSUFFICIENT_FUNDS',
                    'BALANCE_LIMIT',
                  }.contains(failure.code)) ||
              (failure.status == 422 && failure.code == 'INVALID_AMOUNT');
        });
      }
    } on Exception {
      if (mounted) {
        setState(() {
          error = 'Re-authentication failed. Check your account and retry.';
        });
      }
    } finally {
      password.clear();
      if (mounted) {
        setState(() {
          busy = false;
        });
      }
    }
  }

  @override
  Widget build(BuildContext context) {
    if (result?['status'] == 'posted' &&
        result?['receipt_id'] is String &&
        widget.consumer) {
      return ReceiptPage(
        api: widget.api,
        receiptId: result!['receipt_id'] as String,
      );
    }
    final identity = widget.api.identity;
    final needsPassword =
        identity is RecentIdentityGateway &&
        (identity as RecentIdentityGateway).requiresPassword;
    return Scaffold(
      appBar: AppBar(
        title: Text(switch (widget.kind) {
          'transfer' => 'Transfer to Home',
          'adjustment' => 'Owner adjustment',
          _ => 'Simulated top-up',
        }),
      ),
      body: ListView(
        padding: const EdgeInsets.all(16),
        children: [
          const Text('FYP test credit · Simulated funds'),
          if (result == null) ...[
            if (widget.kind == 'transfer' && widget.availableSen != null)
              Text('Available Personal Wallet: ${money(widget.availableSen!)}'),
            if (widget.kind == 'transfer')
              DropdownButtonFormField<String>(
                key: ValueKey('destination-$operationKey'),
                initialValue: destination,
                decoration: const InputDecoration(labelText: 'Home Wallet'),
                items: [
                  for (final home in widget.homes)
                    DropdownMenuItem(
                      value: home['id'] as String,
                      child: Text(
                        widget.consumer
                            ? (home['property_name'] as String? ??
                                  'Home Wallet')
                            : 'Point ${(home['monitoring_point_id'] as String).substring(0, 8)}',
                      ),
                    ),
                ],
                onChanged: submitted
                    ? null
                    : (value) => setState(() {
                        destination = value;
                      }),
              ),
            const SizedBox(height: 12),
            TextField(
              controller: amount,
              enabled: !submitted,
              keyboardType: const TextInputType.numberWithOptions(
                decimal: true,
              ),
              decoration: const InputDecoration(labelText: 'Amount (MYR)'),
            ),
            if (widget.kind == 'adjustment') ...[
              const SizedBox(height: 12),
              DropdownButtonFormField<String>(
                key: ValueKey('direction-$operationKey'),
                initialValue: direction,
                items: const [
                  DropdownMenuItem(value: 'credit', child: Text('Credit')),
                  DropdownMenuItem(value: 'debit', child: Text('Debit')),
                ],
                onChanged: submitted
                    ? null
                    : (value) => setState(() {
                        direction = value!;
                      }),
              ),
              const SizedBox(height: 12),
              TextField(
                controller: reason,
                enabled: !submitted,
                maxLength: 120,
                decoration: const InputDecoration(
                  labelText: 'Reason (required)',
                ),
              ),
              const Text('Recent Firebase re-authentication is required.'),
              if (needsPassword)
                TextField(
                  controller: password,
                  enabled: !busy,
                  obscureText: true,
                  enableSuggestions: false,
                  autocorrect: false,
                  decoration: const InputDecoration(
                    labelText: 'Re-enter password',
                  ),
                ),
            ],
            if (error != null)
              Padding(padding: const EdgeInsets.all(12), child: Text(error!)),
            if (submitted && (terminalFailure || widget.kind != 'transfer'))
              Text(
                terminalFailure
                    ? 'This transaction was declined. Start a new transaction to change the details.'
                    : 'Pending',
              ),
            const SizedBox(height: 16),
            if (!terminalFailure)
              FilledButton(
                onPressed: busy ? null : submit,
                child: Text(
                  busy
                      ? 'Submitting…'
                      : submitted
                      ? 'Retry same request'
                      : widget.demoCheckout && widget.kind == 'topup'
                      ? 'Confirm Demo Payment'
                      : 'Confirm simulated operation',
                ),
              ),
          ] else ...[
            Text(
              result!['status'] == 'pending'
                  ? 'Pending verification'
                  : result!['status'] == 'posted'
                  ? 'Success · simulated transaction posted'
                  : 'Transaction ${result!['status']}',
              style: Theme.of(context).textTheme.titleLarge,
            ),
            Text('Reference: ${result!['id']}'),
            if ((result!['settled_sen'] as int? ?? 0) > 0)
              Text(
                'Applied to outstanding electricity bills: ${money(result!['settled_sen'] as int)}',
              ),
            if (result!['status'] == 'pending')
              OutlinedButton(
                onPressed: busy ? null : refreshPending,
                child: const Text('Check payment status'),
              ),
            if (error != null) Text(error!),
            if (result!['receipt_id'] != null)
              FilledButton(
                onPressed: () => Navigator.of(context).push(
                  MaterialPageRoute<void>(
                    builder: (_) => ReceiptPage(
                      api: widget.api,
                      receiptId: result!['receipt_id'] as String,
                    ),
                  ),
                ),
                child: const Text('View receipt'),
              ),
          ],
          if (terminalFailure)
            OutlinedButton(
              onPressed: busy ? null : startNewTransaction,
              child: const Text('Start New Transaction'),
            ),
        ],
      ),
    );
  }
}

class WalletHistoryPage extends StatefulWidget {
  const WalletHistoryPage({
    required this.api,
    required this.walletId,
    this.consumer = false,
    super.key,
  });
  final ApiClient api;
  final String walletId;
  final bool consumer;
  @override
  State<WalletHistoryPage> createState() => _WalletHistoryPageState();
}

class _WalletHistoryPageState extends State<WalletHistoryPage> {
  final rows = <WalletData>[];
  String? cursor;
  String? error;
  bool busy = false;
  bool done = false;
  bool authorizationLost = false;
  @override
  void initState() {
    super.initState();
    load();
  }

  Future<void> load({bool restart = false}) async {
    if (busy) return;
    if (authorizationLost && !restart) return;
    if (restart) {
      rows.clear();
      cursor = null;
      done = false;
      authorizationLost = false;
    }
    setState(() {
      busy = true;
      error = null;
    });
    try {
      final page = await widget.api.page(
        'wallets/${widget.walletId}/transactions',
        cursor: cursor,
      );
      if (mounted) {
        setState(() {
          rows.addAll(page.items);
          cursor = page.nextCursor;
          done = cursor == null;
        });
      }
    } on Exception catch (failure) {
      if (mounted) {
        setState(() {
          if (failure is ApiFailure &&
              {401, 403, 404}.contains(failure.status)) {
            rows.clear();
            cursor = null;
            done = false;
            authorizationLost = true;
          }
          error = walletError(failure);
        });
      }
    } finally {
      if (mounted) {
        setState(() {
          busy = false;
        });
      }
    }
  }

  @override
  Widget build(BuildContext context) => Scaffold(
    appBar: AppBar(title: const Text('Transaction history')),
    body: ListView(
      padding: const EdgeInsets.all(16),
      children: [
        const Text('FYP test credit · Simulated funds'),
        if (rows.isEmpty && done) const Text('No posted transactions yet.'),
        for (final row in rows)
          if (widget.consumer)
            Padding(
              padding: const EdgeInsets.only(top: 10),
              child: Card(
                child: InkWell(
                  borderRadius: BorderRadius.circular(16),
                  onTap: () => Navigator.of(context).push(
                    MaterialPageRoute<void>(
                      builder: (_) => ReceiptPage(
                        api: widget.api,
                        receiptId: row['receipt_id'] as String,
                      ),
                    ),
                  ),
                  child: Padding(
                    padding: const EdgeInsets.all(18),
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Text(
                          formatTransactionTime(row['posted_at']),
                          style: const TextStyle(
                            color: Color(0xFF6C7480),
                            fontSize: 13,
                          ),
                        ),
                        const SizedBox(height: 8),
                        Row(
                          crossAxisAlignment: CrossAxisAlignment.start,
                          children: [
                            Expanded(
                              child: Text(
                                transactionTitle(row),
                                style: const TextStyle(
                                  fontSize: 16,
                                  fontWeight: FontWeight.w600,
                                ),
                              ),
                            ),
                            const SizedBox(width: 12),
                            Text(
                              signedMoney(row['delta_sen'] as int),
                              style: const TextStyle(
                                fontSize: 16,
                                fontWeight: FontWeight.bold,
                              ),
                            ),
                          ],
                        ),
                        const SizedBox(height: 6),
                        Text(
                          transactionSubtitle(row),
                          style: const TextStyle(
                            color: Color(0xFF6C7480),
                            fontSize: 13,
                          ),
                        ),
                      ],
                    ),
                  ),
                ),
              ),
            )
          else
            Card(
              child: ListTile(
                title: Text(
                  '${money(row['delta_sen'] as int)} · ${row['transaction_type']}',
                ),
                subtitle: Text(
                  '${row['status']} · ${formatMyt(row['posted_at'])}\n${row['transaction_id']}\n${row['reason']}',
                ),
                onTap: () => Navigator.of(context).push(
                  MaterialPageRoute<void>(
                    builder: (_) => ReceiptPage(
                      api: widget.api,
                      receiptId: row['receipt_id'] as String,
                    ),
                  ),
                ),
              ),
            ),
        if (error != null) Text(error!),
        if (busy) const LoadingView(),
        if (authorizationLost && !busy)
          OutlinedButton(
            onPressed: () => load(restart: true),
            child: const Text('Reauthorize and restart history'),
          ),
        if (!done && !busy && !authorizationLost)
          OutlinedButton(
            onPressed: () => load(),
            child: Text(error == null ? 'Load more' : 'Retry'),
          ),
      ],
    ),
  );
}

class ReceiptPage extends StatelessWidget {
  const ReceiptPage({required this.api, required this.receiptId, super.key});
  final ApiClient api;
  final String receiptId;
  @override
  Widget build(BuildContext context) => Scaffold(
    appBar: AppBar(title: const Text('Receipt')),
    body: _ReceiptBody(api: api, receiptId: receiptId),
  );
}

class _ReceiptBody extends StatefulWidget {
  const _ReceiptBody({required this.api, required this.receiptId});
  final ApiClient api;
  final String receiptId;
  @override
  State<_ReceiptBody> createState() => _ReceiptBodyState();
}

class _ReceiptBodyState extends State<_ReceiptBody> {
  late Future<WalletData> receipt;
  bool saving = false;
  @override
  void initState() {
    super.initState();
    refresh();
  }

  void refresh() => setState(() {
    receipt = observeRequest(
      widget.api.request('GET', 'financial/receipts/${widget.receiptId}'),
    );
  });

  Future<void> saveReceipt(WalletData row) async {
    if (saving) return;
    setState(() => saving = true);
    try {
      final saved = await downloadReceipt(row);
      if (mounted && saved) {
        ScaffoldMessenger.of(context)
            .showSnackBar(const SnackBar(content: Text('Receipt PDF saved.')));
      }
    } catch (_) {
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          const SnackBar(content: Text('Could not save receipt. Try again.')),
        );
      }
    } finally {
      if (mounted) setState(() => saving = false);
    }
  }

  @override
  Widget build(BuildContext context) => FutureBuilder<WalletData>(
    future: receipt,
    builder: (context, snapshot) {
      if (snapshot.connectionState != ConnectionState.done) {
        return const LoadingView();
      }
      if (snapshot.hasError) {
        return ErrorView(
          message: walletError(snapshot.error),
          onRetry: refresh,
        );
      }
      final row = snapshot.data!;
      return ListView(
        padding: const EdgeInsets.all(20),
        children: [
          Center(
            child: ConstrainedBox(
              constraints: const BoxConstraints(maxWidth: 560),
              child: Card(
                child: Padding(
                  padding: const EdgeInsets.all(24),
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.stretch,
                    children: [
                      const Center(
                        child: CircleAvatar(
                          radius: 30,
                          backgroundColor: Color(0xFF18794E),
                          child: Icon(
                            Icons.check,
                            size: 36,
                            color: Colors.white,
                          ),
                        ),
                      ),
                      const SizedBox(height: 12),
                      Center(
                        child: Text(
                          row['transaction_type'] == 'transfer'
                              ? 'Transfer successful'
                              : 'Transaction successful',
                          style: const TextStyle(
                            fontSize: 20,
                            fontWeight: FontWeight.bold,
                            color: Color(0xFF18794E),
                          ),
                        ),
                      ),
                      const SizedBox(height: 8),
                      Center(
                        child: Text(
                          money(row['amount_sen'] as int),
                          style: const TextStyle(
                            fontSize: 36,
                            fontWeight: FontWeight.w900,
                          ),
                        ),
                      ),
                      const SizedBox(height: 8),
                      Center(child: Text(formatMyt(row['posted_at']))),
                      const SizedBox(height: 20),
                      const Divider(),
                      for (final entry in receiptDetails(row).entries)
                        Padding(
                          padding: const EdgeInsets.symmetric(vertical: 12),
                          child: Row(
                            crossAxisAlignment: CrossAxisAlignment.start,
                            children: [
                              Expanded(
                                child: Text(
                                  entry.key,
                                  style: const TextStyle(
                                    color: Color(0xFF6C7480),
                                  ),
                                ),
                              ),
                              const SizedBox(width: 16),
                              Expanded(
                                flex: 2,
                                child: SelectableText(
                                  entry.value,
                                  textAlign: TextAlign.end,
                                  style: const TextStyle(
                                    fontWeight: FontWeight.w600,
                                  ),
                                ),
                              ),
                            ],
                          ),
                        ),
                      const Divider(),
                      const Text(
                        'EaZy local test receipt · Simulated funds',
                        textAlign: TextAlign.center,
                      ),
                      const SizedBox(height: 16),
                      FilledButton.icon(
                        icon: saving
                            ? const SizedBox(
                                width: 18,
                                height: 18,
                                child: CircularProgressIndicator(
                                  strokeWidth: 2,
                                ),
                              )
                            : const Icon(Icons.download_outlined),
                        label: Text(
                          saving ? 'Preparing PDF…' : 'Download receipt PDF',
                        ),
                        onPressed: saving ? null : () => saveReceipt(row),
                      ),
                    ],
                  ),
                ),
              ),
            ),
          ),
        ],
      );
    },
  );
}

Map<String, String> receiptDetails(WalletData row) => {
  'Reference number': '${row['transaction_id']}',
  'Date and time': formatMyt(row['posted_at']),
  'Transaction': transactionTitle(row),
  'From': accountLabel(row['source_type']),
  'To': row['destination_type'] == 'home' && row['property_name'] is String
      ? '${row['property_name']} · Home Wallet'
      : accountLabel(row['destination_type']),
  'Amount': money(row['amount_sen'] as int),
  'Status': 'Successful',
  if ((row['settled_sen'] as int? ?? 0) > 0)
    'Applied to bills': money(row['settled_sen'] as int),
};

Future<Uint8List> receiptPdf(WalletData row) async {
  final font = pw.Font.ttf(
    await rootBundle.load('assets/NotoSansSC-Regular.ttf'),
  );
  final doc = pw.Document(
    theme: pw.ThemeData.withFont(
      base: font,
      bold: pw.Font.helveticaBold(),
      fontFallback: [font],
    ),
  );
  const green = PdfColor.fromInt(0x18794E);
  doc.addPage(
    pw.MultiPage(
      pageFormat: PdfPageFormat.a4,
      margin: const pw.EdgeInsets.symmetric(horizontal: 64, vertical: 48),
      build: (_) => [
        pw.Text(
          'EaZy',
          style: pw.TextStyle(fontSize: 28, fontWeight: pw.FontWeight.bold),
        ),
        pw.SizedBox(height: 16),
        pw.Divider(color: PdfColors.grey300),
        pw.Center(
          child: pw.Text(
            'Successful',
            style: pw.TextStyle(
              fontSize: 23,
              fontWeight: pw.FontWeight.bold,
              color: green,
            ),
          ),
        ),
        pw.SizedBox(height: 10),
        pw.Center(
          child: pw.Text(
            money(row['amount_sen'] as int),
            style: pw.TextStyle(fontSize: 32, fontWeight: pw.FontWeight.bold),
          ),
        ),
        pw.SizedBox(height: 24),
        for (final detail in receiptDetails(row).entries)
          pw.Padding(
            padding: const pw.EdgeInsets.symmetric(vertical: 10),
            child: pw.Row(
              crossAxisAlignment: pw.CrossAxisAlignment.start,
              children: [
                pw.Expanded(
                  child: pw.Text(
                    detail.key,
                    style: const pw.TextStyle(color: PdfColors.grey700),
                  ),
                ),
                pw.SizedBox(width: 20),
                pw.Expanded(
                  flex: 2,
                  child: pw.Text(
                    detail.value.replaceAll('·', '-'),
                    textAlign: pw.TextAlign.right,
                    style: pw.TextStyle(fontWeight: pw.FontWeight.bold),
                  ),
                ),
              ],
            ),
          ),
        pw.SizedBox(height: 14),
        pw.Divider(color: PdfColors.grey300),
        pw.Text(
          'This computer-generated EaZy receipt records a local simulated transaction. No signature is required.',
          style: const pw.TextStyle(fontSize: 10, color: PdfColors.grey700),
        ),
      ],
    ),
  );
  return doc.save();
}

Future<bool> downloadReceipt(WalletData row) async {
  final bytes = await receiptPdf(row);
  final ref = row['receipt_id'] as String;
  final saved = await FileSaver.instance.saveAs(
    name: 'EaZy-Receipt-$ref',
    bytes: bytes,
    fileExtension: 'pdf',
    mimeType: MimeType.pdf,
  );
  return saved != null && saved.isNotEmpty;
}

// Available through the explicit /test-admin route; ordinary navigation has no link.
class TestAdminPage extends StatefulWidget {
  const TestAdminPage({required this.api, super.key});
  final ApiClient api;
  @override
  State<TestAdminPage> createState() => _TestAdminPageState();
}

class _TestAdminPageState extends State<TestAdminPage> {
  late Future<List<WalletData>> requests;
  final keys = <String, String>{};
  final decisions = <String, bool>{};
  bool busy = false;
  String? message;
  @override
  void initState() {
    super.initState();
    refresh();
  }

  void refresh() => setState(() {
    requests = observeRequest(widget.api.records('admin/topup-requests'));
  });
  Future<void> decide(WalletData row, bool approve) async {
    final operationId = row['id'] as String;
    final previous = decisions[operationId];
    if (previous != null && previous != approve) {
      setState(() {
        message = 'Retry the original decision first.';
      });
      return;
    }
    final key = keys.putIfAbsent(operationId, newKey);
    decisions[operationId] = approve;
    setState(() {
      busy = true;
      message = null;
    });
    try {
      final result = await widget.api.request(
        'POST',
        'admin/topup-requests/$operationId/${approve ? 'approve' : 'reject'}',
        body: {'idempotency_key': key},
      );
      if (mounted) {
        setState(() {
          message = 'Request ${result['status']}';
        });
        refresh();
      }
    } on Exception catch (error) {
      if (mounted) {
        setState(() {
          message = walletError(error);
        });
      }
    } finally {
      if (mounted) {
        setState(() {
          busy = false;
        });
      }
    }
  }

  @override
  Widget build(BuildContext context) => Scaffold(
    appBar: AppBar(title: const Text('Test administrator · simulated funding')),
    body: FutureBuilder<List<WalletData>>(
      future: requests,
      builder: (context, snapshot) {
        if (snapshot.connectionState != ConnectionState.done) {
          return const LoadingView();
        }
        if (snapshot.hasError) {
          return ErrorView(
            message: walletError(snapshot.error),
            onRetry: refresh,
          );
        }
        return ListView(
          padding: const EdgeInsets.all(16),
          children: [
            const Text(
              'FYP test credit. Only allowlisted verifiers can decide requests. A separate verifier is required.',
            ),
            if (message != null) Text(message!),
            if (snapshot.data!.isEmpty)
              const Text('No requests pending verification.'),
            for (final row in snapshot.data!)
              Card(
                child: Padding(
                  padding: const EdgeInsets.all(12),
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(
                        '${money(row['amount_sen'] as int)} · Pending verification',
                      ),
                      SelectableText(
                        'Request ${row['id']}\nRequester ${row['requester_uid']}\nDestination ${row['destination_wallet_id']}\n${formatMyt(row['created_at'])}',
                      ),
                      Wrap(
                        spacing: 8,
                        children: [
                          FilledButton(
                            onPressed: busy ? null : () => decide(row, true),
                            child: const Text('Approve simulated credit'),
                          ),
                          OutlinedButton(
                            onPressed: busy ? null : () => decide(row, false),
                            child: const Text('Reject'),
                          ),
                        ],
                      ),
                    ],
                  ),
                ),
              ),
            TextButton(
              onPressed: busy ? null : refresh,
              child: const Text('Refresh requests'),
            ),
          ],
        );
      },
    ),
  );
}
